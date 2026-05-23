"""Delete pages view."""

from __future__ import annotations

from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.core.page_deleter import delete_pages
from app.exceptions.pdf_toolkit_exception import PDFToolkitError
from app.gui.components import (
    Card,
    OutputFolderPicker,
    ToolView,
    label,
    muted_label,
    select_pdf_file,
)
from app.utils.validators import get_pdf_page_count


class DeletePagesView(ToolView):
    """UI for creating a copy with selected pages removed."""

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "Delete Pages", "Create a new PDF without selected pages.")
        self.pdf_path: Path | None = None
        self.page_count = 0

        source_card = Card(self)
        source_card.grid(row=2, column=0, sticky="ew", padx=4, pady=4)
        source_card.grid_columnconfigure(0, weight=1)
        self.source_label = muted_label(source_card, "No PDF selected", 0, padx=18, pady=(16, 8))
        self.register_action(ctk.CTkButton(source_card, text="Select PDF", command=self.choose_pdf)).grid(
            row=1, column=0, sticky="ew", padx=18, pady=(0, 18)
        )

        form_card = Card(self)
        form_card.grid(row=3, column=0, sticky="ew", padx=4, pady=12)
        form_card.grid_columnconfigure(0, weight=1)
        label(form_card, "Pages to remove", 0, padx=18, pady=(16, 6))
        self.ranges_entry = ctk.CTkEntry(form_card, placeholder_text="2, 4-6")
        self.ranges_entry.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 12))
        label(form_card, "Output folder", 2, padx=18, pady=(0, 6))
        self.output_folder = OutputFolderPicker(form_card, controller)
        self.output_folder.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 12))
        label(form_card, "Output file name", 4, padx=18, pady=(0, 6))
        self.output_name = ctk.CTkEntry(form_card)
        self.output_name.insert(0, "pages_deleted.pdf")
        self.output_name.grid(row=5, column=0, sticky="ew", padx=18, pady=(0, 18))

        self.register_action(
            ctk.CTkButton(self, text="Delete Pages From Copy", height=42, command=self.run_delete)
        ).grid(row=4, column=0, sticky="ew", padx=4, pady=(4, 0))

    def choose_pdf(self) -> None:
        path = select_pdf_file()
        if not path:
            return
        try:
            self.page_count = get_pdf_page_count(path)
        except PDFToolkitError as exc:
            messagebox.showerror("Cannot open PDF", str(exc))
            return
        self.pdf_path = path
        self.controller.add_recent(path)
        self.source_label.configure(text=f"{path.name} - {self.page_count} pages")

    def run_delete(self) -> None:
        if not self.pdf_path:
            messagebox.showerror("No PDF selected", "Select one PDF file.")
            return
        confirmed = messagebox.askyesno(
            "Confirm page deletion",
            "A new PDF will be created. The original file will not be modified.",
        )
        if not confirmed:
            return
        output_name = self.output_name.get().strip() or "pages_deleted.pdf"
        ranges = self.ranges_entry.get().strip()

        def worker(progress):
            return delete_pages(
                self.pdf_path,
                ranges,
                self.output_folder.get(),
                output_name,
                progress_callback=progress,
            )

        self.controller.run_task("Delete Pages", worker)

