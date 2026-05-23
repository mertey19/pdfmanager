"""Recent files view."""

from __future__ import annotations

from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.gui.components import Card, SURFACE, TextListBox, ToolView, muted_label


class RecentFilesView(ToolView):
    """UI for recent PDF files."""

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "Recent Files", "Last opened PDF files.")
        self.paths: list[Path] = []

        card = Card(self)
        card.grid(row=2, column=0, sticky="nsew", padx=4, pady=4)
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        self.summary = muted_label(card, "", 0, padx=18, pady=(16, 8))
        self.listbox = TextListBox(card, height=12)
        self.listbox.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        self.listbox.listbox.bind("<Double-Button-1>", lambda _event: self.open_selected())

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        buttons.grid_columnconfigure((0, 1, 2, 3), weight=1)
        ctk.CTkButton(buttons, text="Open in Viewer", command=self.open_selected).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ctk.CTkButton(
            buttons, text="Remove Selected",
            fg_color=SURFACE, hover_color="#36363e",
            command=self.remove_selected,
        ).grid(row=0, column=1, sticky="ew", padx=6)
        ctk.CTkButton(
            buttons, text="Refresh",
            fg_color=SURFACE, hover_color="#36363e",
            command=self.refresh,
        ).grid(row=0, column=2, sticky="ew", padx=6)
        ctk.CTkButton(
            buttons, text="Clear All",
            fg_color=SURFACE, hover_color="#36363e",
            command=self.clear,
        ).grid(row=0, column=3, sticky="ew", padx=(6, 0))
        self.refresh()

    def refresh(self) -> None:
        self.paths = self.controller.recent_files.load()
        if not self.controller.settings.remember_recent_files:
            self.paths = []
        if not self.paths:
            self.summary.configure(text="No recent files")
            self.listbox.set_items([])
            return
        missing_count = sum(1 for path in self.paths if not path.exists())
        summary = f"{len(self.paths)} files"
        if missing_count:
            summary += f"  ({missing_count} missing)"
        self.summary.configure(text=summary)
        items = []
        for path in self.paths:
            marker = "" if path.exists() else "[missing]  "
            items.append(f"{marker}{path}")
        self.listbox.set_items(items)

    def clear(self) -> None:
        if not self.paths:
            return
        confirmed = messagebox.askyesno(
            "Clear recent files",
            "Remove all entries from the recent files list?",
        )
        if not confirmed:
            return
        self.controller.recent_files.clear()
        self.refresh()

    def remove_selected(self) -> None:
        index = self.listbox.selected_index()
        if index is None or index >= len(self.paths):
            messagebox.showinfo("No file selected", "Select an entry first.")
            return
        removed = self.paths.pop(index)
        self.controller.recent_files.save(self.paths)
        self.refresh()
        self.controller.log_service.info(f"Removed from recent: {removed.name}")

    def open_selected(self) -> None:
        index = self.listbox.selected_index()
        if index is None or index >= len(self.paths):
            messagebox.showinfo("No file selected", "Select a recent PDF first.")
            return
        path = self.paths[index]
        if not path.exists():
            confirmed = messagebox.askyesno(
                "File missing",
                f"'{path.name}' no longer exists at:\n{path}\n\nRemove it from recent files?",
            )
            if confirmed:
                self.paths.pop(index)
                self.controller.recent_files.save(self.paths)
                self.refresh()
            return
        self.controller.open_pdf_in_viewer(path)
