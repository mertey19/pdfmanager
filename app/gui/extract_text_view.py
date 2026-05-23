"""Extract text view."""

from __future__ import annotations

from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.core.text_extractor import extract_text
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


class ExtractTextView(ToolView):
    """UI for extracting PDF text."""

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "Extract Text", "Save PDF text to a .txt file.")
        self.pdf_path: Path | None = None
        self.page_count = 0
        self.include_page_numbers = ctk.BooleanVar(value=True)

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
        label(form_card, "Page ranges", 0, padx=18, pady=(16, 6))
        self.ranges_entry = ctk.CTkEntry(form_card, placeholder_text="Leave blank for all pages")
        self.ranges_entry.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 12))
        ctk.CTkCheckBox(
            form_card,
            text="Include page numbers",
            variable=self.include_page_numbers,
        ).grid(row=2, column=0, sticky="w", padx=18, pady=(0, 12))
        label(form_card, "Output folder", 3, padx=18, pady=(0, 6))
        self.output_folder = OutputFolderPicker(form_card, controller)
        self.output_folder.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 12))
        label(form_card, "Output file name", 5, padx=18, pady=(0, 6))
        self.output_name = ctk.CTkEntry(form_card)
        self.output_name.insert(0, "extracted_text.txt")
        self.output_name.grid(row=6, column=0, sticky="ew", padx=18, pady=(0, 18))

        preview_card = Card(self)
        preview_card.grid(row=4, column=0, sticky="nsew", padx=4, pady=4)
        preview_card.grid_columnconfigure(0, weight=1)
        preview_card.grid_rowconfigure(1, weight=1)
        label(preview_card, "Preview", 0, padx=18, pady=(16, 6))
        self.preview = ctk.CTkTextbox(preview_card, height=150)
        self.preview.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))

        self.register_action(
            ctk.CTkButton(self, text="Extract Text", height=42, command=self.run_extract)
        ).grid(row=5, column=0, sticky="ew", padx=4, pady=(10, 0))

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

    def run_extract(self) -> None:
        if not self.pdf_path:
            messagebox.showerror("No PDF selected", "Select one PDF file.")
            return
        output_name = self.output_name.get().strip() or "extracted_text.txt"
        ranges = self.ranges_entry.get().strip() or None

        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", "Extracting text...")

        def worker(progress):
            return extract_text(
                self.pdf_path,
                self.output_folder.get(),
                output_name,
                page_ranges=ranges,
                include_page_numbers=self.include_page_numbers.get(),
                progress_callback=progress,
            )

        self.controller.run_task(
            "Extract Text",
            worker,
            on_success=self.show_preview,
            on_failure=self.clear_preview,
        )

    def show_preview(self, payload) -> None:
        if not isinstance(payload, tuple) or len(payload) < 2:
            return
        _result, preview_text = payload
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", preview_text)

    def clear_preview(self, _exc: Exception) -> None:
        self.preview.delete("1.0", "end")

