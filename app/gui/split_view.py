"""Split PDF view."""

from __future__ import annotations

from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.core.pdf_splitter import (
    SPLIT_CUSTOM_RANGES,
    SPLIT_EVERY_N_PAGES,
    SPLIT_EVERY_PAGE,
    preview_split_outputs,
    split_pdf,
)
from app.exceptions.pdf_toolkit_exception import PDFToolkitError, ValidationError
from app.gui.components import (
    Card,
    OutputFolderPicker,
    TextListBox,
    ToolView,
    label,
    muted_label,
    select_pdf_file,
)
from app.utils.validators import get_pdf_page_count


class SplitView(ToolView):
    """UI for splitting a PDF."""

    MODE_MAP = {
        "Every page": SPLIT_EVERY_PAGE,
        "Ranges": SPLIT_CUSTOM_RANGES,
        "Every N": SPLIT_EVERY_N_PAGES,
    }

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "Split PDF", "Create multiple PDFs from one source file.")
        self.pdf_path: Path | None = None
        self.page_count = 0

        source_card = Card(self)
        source_card.grid(row=2, column=0, sticky="ew", padx=4, pady=4)
        source_card.grid_columnconfigure(0, weight=1)
        self.source_label = muted_label(source_card, "No PDF selected", 0, padx=18, pady=(16, 8))
        self.register_action(ctk.CTkButton(source_card, text="Select PDF", command=self.choose_pdf)).grid(
            row=1, column=0, sticky="ew", padx=18, pady=(0, 18)
        )

        options_card = Card(self)
        options_card.grid(row=3, column=0, sticky="ew", padx=4, pady=12)
        options_card.grid_columnconfigure(0, weight=1)
        label(options_card, "Split mode", 0, padx=18, pady=(16, 6))
        self.mode_segment = ctk.CTkSegmentedButton(
            options_card,
            values=list(self.MODE_MAP.keys()),
            command=lambda _: self.preview_outputs(),
        )
        self.mode_segment.set("Every page")
        self.mode_segment.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))

        label(options_card, "Page ranges", 2, padx=18, pady=(0, 6))
        self.ranges_entry = ctk.CTkEntry(options_card, placeholder_text="1-3, 5, 7-10")
        self.ranges_entry.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 12))
        label(options_card, "Pages per output", 4, padx=18, pady=(0, 6))
        self.every_n_entry = ctk.CTkEntry(options_card)
        self.every_n_entry.insert(0, "5")
        self.every_n_entry.grid(row=5, column=0, sticky="ew", padx=18, pady=(0, 16))

        output_card = Card(self)
        output_card.grid(row=4, column=0, sticky="ew", padx=4, pady=4)
        output_card.grid_columnconfigure(0, weight=1)
        label(output_card, "Output folder", 0, padx=18, pady=(16, 6))
        self.output_folder = OutputFolderPicker(output_card, controller)
        self.output_folder.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))
        self.register_action(ctk.CTkButton(output_card, text="Preview Output Files", command=self.preview_outputs)).grid(
            row=2, column=0, sticky="ew", padx=18, pady=(0, 14)
        )
        self.preview_list = TextListBox(output_card, height=5)
        self.preview_list.grid(row=3, column=0, sticky="nsew", padx=18, pady=(0, 18))

        self.split_button = self.register_action(
            ctk.CTkButton(self, text="Split PDF", height=42, command=self.run_split)
        )
        self.split_button.grid(row=5, column=0, sticky="ew", padx=4, pady=(10, 0))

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
        self.preview_outputs()

    def _params(self) -> tuple[str, str, int | None]:
        mode = self.MODE_MAP[self.mode_segment.get()]
        every_n: int | None = None
        if mode == SPLIT_EVERY_N_PAGES:
            try:
                every_n = int(self.every_n_entry.get().strip())
            except ValueError as exc:
                raise ValidationError("Pages per output must be a whole number.") from exc
        return mode, self.ranges_entry.get().strip(), every_n

    def preview_outputs(self) -> None:
        if not self.pdf_path:
            return
        try:
            mode, ranges_text, every_n = self._params()
            outputs = preview_split_outputs(
                self.pdf_path,
                self.output_folder.get(),
                mode=mode,
                ranges_text=ranges_text,
                every_n_pages=every_n,
            )
        except PDFToolkitError as exc:
            self.preview_list.set_items([str(exc)])
            return
        self.preview_list.set_items([path.name for path in outputs])

    def run_split(self) -> None:
        if not self.pdf_path:
            messagebox.showerror("No PDF selected", "Select one PDF file.")
            return
        try:
            mode, ranges_text, every_n = self._params()
        except PDFToolkitError as exc:
            messagebox.showerror("Invalid split options", str(exc))
            return

        def worker(progress):
            return split_pdf(
                self.pdf_path,
                self.output_folder.get(),
                mode=mode,
                ranges_text=ranges_text,
                every_n_pages=every_n,
                progress_callback=progress,
            )

        self.controller.run_task("Split PDF", worker)

