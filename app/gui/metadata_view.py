"""PDF metadata view."""

from __future__ import annotations

from tkinter import messagebox

import customtkinter as ctk

from app.core.metadata_reader import read_pdf_metadata
from app.exceptions.pdf_toolkit_exception import PDFToolkitError
from app.gui.components import Card, ToolView, label, muted_label, select_pdf_file


class MetadataView(ToolView):
    """UI for displaying PDF metadata."""

    FIELDS = [
        ("File name", "file_name"),
        ("File size", "file_size"),
        ("Total pages", "total_page_count"),
        ("Title", "title"),
        ("Author", "author"),
        ("Subject", "subject"),
        ("Creator", "creator"),
        ("Producer", "producer"),
        ("Creation date", "creation_date"),
        ("Modification date", "modification_date"),
        ("Encrypted", "encrypted"),
        ("Path", "file_path"),
    ]

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "PDF Metadata", "Inspect basic PDF properties.")
        self.values: dict[str, ctk.CTkLabel] = {}
        self.current_path = None

        source_card = Card(self)
        source_card.grid(row=2, column=0, sticky="ew", padx=4, pady=4)
        source_card.grid_columnconfigure(0, weight=1)
        self.source_label = muted_label(source_card, "No PDF selected", 0, padx=18, pady=(16, 8))
        self.register_action(ctk.CTkButton(source_card, text="Select PDF", command=self.choose_pdf)).grid(
            row=1, column=0, sticky="ew", padx=18, pady=(0, 18)
        )

        metadata_card = Card(self)
        metadata_card.grid(row=3, column=0, sticky="nsew", padx=4, pady=12)
        metadata_card.grid_columnconfigure(1, weight=1)
        for row, (title, key) in enumerate(self.FIELDS):
            label(metadata_card, title, row, 0, padx=(18, 12), pady=8)
            value = muted_label(metadata_card, "", row, 1, padx=(0, 18), pady=8)
            value.configure(wraplength=620)
            self.values[key] = value

    def choose_pdf(self) -> None:
        path = select_pdf_file()
        if not path:
            return
        try:
            metadata = read_pdf_metadata(path)
        except PDFToolkitError as exc:
            messagebox.showerror("Cannot read metadata", str(exc))
            return
        self.controller.add_recent(path)
        self.current_path = path
        self.source_label.configure(text=metadata["file_name"])
        for _title, key in self.FIELDS:
            value = metadata.get(key, "")
            if isinstance(value, bool):
                value = "Yes" if value else "No"
            self.values[key].configure(text=str(value) if value else "-")

    def refresh(self) -> None:
        if self.current_path is None or not self.current_path.exists():
            self.current_path = None
            self.source_label.configure(text="No PDF selected")
            for _title, key in self.FIELDS:
                self.values[key].configure(text="-")

