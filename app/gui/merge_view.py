"""Merge PDFs view."""

from __future__ import annotations

from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.core.pdf_merger import describe_pdf, merge_pdfs
from app.exceptions.pdf_toolkit_exception import PDFToolkitError
from app.gui.components import (
    Card,
    OutputFolderPicker,
    TextListBox,
    ToolView,
    label,
    muted_label,
    select_pdf_files,
)


class MergeView(ToolView):
    """UI for merging multiple PDFs."""

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "Merge PDFs", "Combine selected PDFs into a new file.")
        self.selected_files: list[Path] = []
        self.page_counts: dict[Path, int] = {}

        card = Card(self)
        card.grid(row=2, column=0, sticky="nsew", padx=4, pady=4)
        card.grid_columnconfigure(0, weight=1)

        self.summary_label = muted_label(card, "0 PDFs selected", 0, padx=18, pady=(16, 6))
        self.file_list = TextListBox(card, height=8)
        self.file_list.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        for index in range(5):
            actions.grid_columnconfigure(index, weight=1)
        self.register_action(
            ctk.CTkButton(actions, text="Add PDFs", command=self.add_files)
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(actions, text="Move Up", command=lambda: self.move_selected(-1)).grid(
            row=0, column=1, sticky="ew", padx=4
        )
        ctk.CTkButton(actions, text="Move Down", command=lambda: self.move_selected(1)).grid(
            row=0, column=2, sticky="ew", padx=4
        )
        ctk.CTkButton(actions, text="Remove", command=self.remove_selected).grid(
            row=0, column=3, sticky="ew", padx=4
        )
        ctk.CTkButton(actions, text="Clear", command=self.clear_files).grid(
            row=0, column=4, sticky="ew", padx=(8, 0)
        )

        output_card = Card(self)
        output_card.grid(row=3, column=0, sticky="ew", padx=4, pady=12)
        output_card.grid_columnconfigure(0, weight=1)
        label(output_card, "Output folder", 0, padx=18, pady=(16, 6))
        self.output_folder = OutputFolderPicker(output_card, controller)
        self.output_folder.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 12))
        label(output_card, "Output file name", 2, padx=18, pady=(0, 6))
        self.output_name = ctk.CTkEntry(output_card)
        self.output_name.insert(0, "merged.pdf")
        self.output_name.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 18))

        self.merge_button = self.register_action(
            ctk.CTkButton(self, text="Merge PDFs", height=42, command=self.run_merge)
        )
        self.merge_button.grid(row=4, column=0, sticky="ew", padx=4, pady=(2, 0))

    def add_files(self) -> None:
        paths = select_pdf_files()
        if not paths:
            return
        errors: list[str] = []
        for path in paths:
            try:
                pdf_path, page_count = describe_pdf(path)
            except PDFToolkitError as exc:
                errors.append(str(exc))
                continue
            if pdf_path not in self.selected_files:
                self.selected_files.append(pdf_path)
                self.page_counts[pdf_path] = page_count
                self.controller.add_recent(pdf_path)
        self.refresh_list()
        if errors:
            messagebox.showwarning("PDF skipped", "\n".join(errors))

    def refresh_list(self) -> None:
        items = [
            f"{index}. {path.name} - {self.page_counts.get(path, '?')} pages"
            for index, path in enumerate(self.selected_files, start=1)
        ]
        self.file_list.set_items(items)
        total_pages = sum(self.page_counts.get(path, 0) for path in self.selected_files)
        self.summary_label.configure(
            text=f"{len(self.selected_files)} PDFs selected - {total_pages} pages"
        )

    def move_selected(self, direction: int) -> None:
        index = self.file_list.selected_index()
        if index is None:
            return
        new_index = index + direction
        if new_index < 0 or new_index >= len(self.selected_files):
            return
        self.selected_files[index], self.selected_files[new_index] = (
            self.selected_files[new_index],
            self.selected_files[index],
        )
        self.refresh_list()
        self.file_list.listbox.selection_set(new_index)

    def remove_selected(self) -> None:
        index = self.file_list.selected_index()
        if index is None:
            return
        path = self.selected_files.pop(index)
        self.page_counts.pop(path, None)
        self.refresh_list()

    def clear_files(self) -> None:
        self.selected_files.clear()
        self.page_counts.clear()
        self.refresh_list()

    def run_merge(self) -> None:
        if not self.selected_files:
            messagebox.showerror("No PDFs selected", "Select at least one PDF file.")
            return

        output_name = self.output_name.get().strip() or "merged.pdf"
        output_folder = self.output_folder.get()

        def worker(progress):
            return merge_pdfs(
                self.selected_files,
                output_folder,
                output_name,
                progress_callback=progress,
            )

        self.controller.run_task("Merge PDFs", worker)

