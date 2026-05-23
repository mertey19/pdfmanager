"""Reusable CustomTkinter components."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Any

import customtkinter as ctk

from app.services.file_service import resolve_default_output_folder

# ---------------------------------------------------------------------------
# Design Tokens
# ---------------------------------------------------------------------------
BG = "#0e0e11"
SIDEBAR = "#111215"
PANEL = "#18181b"
PANEL_ALT = "#202027"
SURFACE = "#28282e"
BORDER = "#38383f"
TEXT = "#f5f2ed"
MUTED = "#9a938a"
ACCENT = "#4fd1b1"
ACCENT_HOVER = "#6edfc7"
ACCENT_DARK = "#147d6f"
ACCENT_SUBTLE = "#09302b"
DANGER = "#e05656"
SUCCESS = "#5cc889"
WARNING = "#e3a23b"
WARM = "#d6b36a"

# ---------------------------------------------------------------------------
# File Pickers
# ---------------------------------------------------------------------------

def select_pdf_file() -> Path | None:
    selected = filedialog.askopenfilename(
        title="Select PDF",
        filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
    )
    return Path(selected) if selected else None


def select_pdf_files() -> list[Path]:
    selected = filedialog.askopenfilenames(
        title="Select PDFs",
        filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
    )
    return [Path(path) for path in selected]


def select_output_folder(initial: str | None = None) -> Path | None:
    selected = filedialog.askdirectory(
        title="Choose Output Folder",
        initialdir=str(resolve_default_output_folder(initial)),
    )
    return Path(selected) if selected else None


# ---------------------------------------------------------------------------
# Base View
# ---------------------------------------------------------------------------

class ToolView(ctk.CTkFrame):
    """Base class for application views."""

    def __init__(self, parent: Any, controller: Any, title: str, subtitle: str = "") -> None:
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.action_buttons: list[ctk.CTkButton] = []
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 16))
        header.grid_columnconfigure(0, weight=1)

        # Short accent line above title
        ctk.CTkFrame(header, width=44, height=3, fg_color=ACCENT, corner_radius=999).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=TEXT,
        ).grid(row=1, column=0, sticky="w")
        if subtitle:
            ctk.CTkLabel(
                header, text=subtitle, text_color=MUTED, font=ctk.CTkFont(size=13)
            ).grid(row=2, column=0, sticky="w", pady=(4, 0))

    def register_action(self, button: ctk.CTkButton) -> ctk.CTkButton:
        self.action_buttons.append(button)
        return button

    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        for button in self.action_buttons:
            button.configure(state=state)


# ---------------------------------------------------------------------------
# Card
# ---------------------------------------------------------------------------

class Card(ctk.CTkFrame):
    """A compact rounded panel used for form sections."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(
            parent,
            fg_color=PANEL,
            border_color=BORDER,
            border_width=1,
            corner_radius=12,
            **kwargs,
        )
        self.grid_columnconfigure(0, weight=1)


# ---------------------------------------------------------------------------
# Status Dot
# ---------------------------------------------------------------------------

class StatusDot(ctk.CTkFrame):
    """Small colored circle that communicates operation status."""

    COLORS: dict[str, str] = {
        "idle": "#6b7280",
        "working": "#60a5fa",
        "success": SUCCESS,
        "error": DANGER,
    }

    def __init__(self, parent: Any, status: str = "idle", size: int = 10) -> None:
        super().__init__(
            parent,
            width=size,
            height=size,
            fg_color=self.COLORS.get(status, self.COLORS["idle"]),
            corner_radius=999,
        )

    def set_status(self, status: str) -> None:
        self.configure(fg_color=self.COLORS.get(status, self.COLORS["idle"]))


# ---------------------------------------------------------------------------
# Output Folder Picker
# ---------------------------------------------------------------------------

class OutputFolderPicker(ctk.CTkFrame):
    """Output folder entry with a browse button."""

    def __init__(self, parent: Any, controller: Any) -> None:
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.grid_columnconfigure(0, weight=1)
        self.variable = tk.StringVar(value=str(controller.default_output_folder()))
        self.entry = ctk.CTkEntry(
            self,
            textvariable=self.variable,
            height=38,
            fg_color=PANEL_ALT,
            border_color=BORDER,
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(
            self,
            text="Browse",
            width=96,
            height=38,
            fg_color=SURFACE,
            hover_color="#36363e",
            text_color=TEXT,
            corner_radius=8,
            command=self.browse,
        ).grid(row=0, column=1, sticky="e")

    def browse(self) -> None:
        folder = select_output_folder(self.variable.get())
        if folder:
            self.variable.set(str(folder))

    def get(self) -> str:
        return self.variable.get().strip()

    def set(self, value: str) -> None:
        self.variable.set(value)


# ---------------------------------------------------------------------------
# Text List Box
# ---------------------------------------------------------------------------

class TextListBox(ctk.CTkFrame):
    """A styled Tk listbox wrapper."""

    def __init__(self, parent: Any, height: int = 8, selectmode: str = "browse") -> None:
        super().__init__(parent, fg_color=PANEL_ALT, border_color=BORDER, border_width=1, corner_radius=10)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.listbox = tk.Listbox(
            self,
            height=height,
            selectmode=selectmode,
            bg="#141417",
            fg=TEXT,
            selectbackground=ACCENT_DARK,
            selectforeground="#ffffff",
            highlightthickness=0,
            relief="flat",
            activestyle="none",
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        scrollbar = tk.Scrollbar(self, command=self.listbox.yview, width=12)
        self.listbox.configure(yscrollcommand=scrollbar.set)
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        scrollbar.grid(row=0, column=1, sticky="ns", pady=10, padx=(0, 6))

    def set_items(self, items: list[str]) -> None:
        self.listbox.delete(0, tk.END)
        for item in items:
            self.listbox.insert(tk.END, item)

    def clear(self) -> None:
        self.listbox.delete(0, tk.END)

    def selected_index(self) -> int | None:
        selection = self.listbox.curselection()
        return int(selection[0]) if selection else None


# ---------------------------------------------------------------------------
# Label helpers
# ---------------------------------------------------------------------------

def label(parent: Any, text: str, row: int, column: int = 0, **kwargs: Any) -> ctk.CTkLabel:
    widget = ctk.CTkLabel(
        parent,
        text=text,
        text_color=TEXT,
        anchor="w",
        font=ctk.CTkFont(size=13, weight="bold"),
    )
    widget.grid(row=row, column=column, sticky="w", **kwargs)
    return widget


def muted_label(parent: Any, text: str, row: int, column: int = 0, **kwargs: Any) -> ctk.CTkLabel:
    widget = ctk.CTkLabel(
        parent, text=text, text_color=MUTED, anchor="w", font=ctk.CTkFont(size=13)
    )
    widget.grid(row=row, column=column, sticky="w", **kwargs)
    return widget


# ---------------------------------------------------------------------------
# Info Pill
# ---------------------------------------------------------------------------

class InfoPill(ctk.CTkFrame):
    """Small status pill for compact metadata."""

    def __init__(self, parent: Any, text: str, color: str = ACCENT_DARK) -> None:
        super().__init__(parent, fg_color=color, corner_radius=999)
        self.label = ctk.CTkLabel(
            self,
            text=text,
            text_color="#e8fdf9",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.label.grid(row=0, column=0, padx=12, pady=4)

    def set_text(self, text: str) -> None:
        self.label.configure(text=text)


# ---------------------------------------------------------------------------
# Empty State
# ---------------------------------------------------------------------------

class EmptyState(ctk.CTkFrame):
    """Empty-state block with icon, title and description."""

    def __init__(self, parent: Any, title: str, detail: str, icon: str = "PDF") -> None:
        super().__init__(parent, fg_color=PANEL_ALT, border_color=BORDER, border_width=1, corner_radius=12)
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=icon,
            text_color=ACCENT_DARK,
            font=ctk.CTkFont(size=36),
        ).grid(row=0, column=0, pady=(32, 6))
        ctk.CTkLabel(
            self,
            text=title,
            text_color=TEXT,
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=1, column=0, pady=(0, 6))
        ctk.CTkLabel(
            self, text=detail, text_color=MUTED, wraplength=520, font=ctk.CTkFont(size=13)
        ).grid(row=2, column=0, pady=(0, 32), padx=24)


# ---------------------------------------------------------------------------
# Metric Tile
# ---------------------------------------------------------------------------

class MetricTile(ctk.CTkFrame):
    """Small dashboard metric tile."""

    def __init__(self, parent: Any, title: str, value: str, accent: str = ACCENT) -> None:
        super().__init__(parent, fg_color=PANEL, border_color=BORDER, border_width=1, corner_radius=12)
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkFrame(self, width=34, height=3, fg_color=accent, corner_radius=999).grid(
            row=0, column=0, sticky="w", padx=14, pady=(14, 8)
        )
        self.value_label = ctk.CTkLabel(
            self,
            text=value,
            text_color=TEXT,
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        self.value_label.grid(row=1, column=0, sticky="ew", padx=14)
        ctk.CTkLabel(
            self, text=title, text_color=MUTED, anchor="w", font=ctk.CTkFont(size=12)
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(2, 14))

    def set_value(self, value: str) -> None:
        self.value_label.configure(text=value)


# ---------------------------------------------------------------------------
# Tool Card
# ---------------------------------------------------------------------------

class ToolCard(Card):
    """Dashboard action card with accent line, icon, title, description and button."""

    def __init__(
        self,
        parent: Any,
        title: str,
        detail: str,
        button_text: str,
        command: Any,
        *,
        accent: str = ACCENT,
        icon: str = "",
    ) -> None:
        super().__init__(parent)
        self.grid_columnconfigure(0, weight=1)

        # Short colored accent line at top-left
        ctk.CTkFrame(self, width=48, height=3, fg_color=accent, corner_radius=999).grid(
            row=0, column=0, sticky="w", padx=16, pady=(16, 10)
        )

        # Title with optional icon prefix
        title_text = f"{icon}  {title}" if icon else title
        ctk.CTkLabel(
            self,
            text=title_text,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16)

        ctk.CTkLabel(
            self,
            text=detail,
            text_color=MUTED,
            anchor="w",
            wraplength=250,
            font=ctk.CTkFont(size=12),
        ).grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 12))

        ctk.CTkButton(
            self,
            text=button_text,
            height=34,
            fg_color=SURFACE,
            hover_color="#36363e",
            text_color=TEXT,
            font=ctk.CTkFont(size=13),
            corner_radius=8,
            command=command,
        ).grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 16))
