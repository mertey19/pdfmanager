"""Main dashboard view."""

from __future__ import annotations

from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.gui.components import (
    ACCENT,
    ACCENT_DARK,
    BORDER,
    Card,
    InfoPill,
    MetricTile,
    MUTED,
    PANEL_ALT,
    SURFACE,
    TEXT,
    ToolCard,
    ToolView,
    WARM,
    select_pdf_file,
)
from app.utils.formatters import display_path


class DashboardView(ToolView):
    """Launchpad with recent context and tool cards."""

    TOOLS = [
        # (view_key, title, detail, accent, icon)
        ("viewer",        "PDF Viewer",    "Open and preview pages",           ACCENT,    "◉"),
        ("merge",         "Merge PDFs",    "Combine multiple files into one",   ACCENT,    "⊕"),
        ("split",         "Split PDF",     "Divide into multiple output files", "#6fb7ff", "⊟"),
        ("extract_pages", "Extract Pages", "Save selected pages",               WARM,      "▣"),
        ("delete_pages",  "Delete Pages",  "Remove pages from a copy",          "#e58f8f", "⊖"),
        ("extract_text",  "Extract Text",  "Export readable text to .txt",      "#b9a0ff", "≡"),
        ("compress",      "Compress PDF",  "Optimize file size",                "#5cc889", "⊙"),
        ("metadata",      "PDF Metadata",  "View file properties",              WARM,      "☰"),
        ("recent",        "Recent Files",  "Reopen previous PDFs",              "#6fb7ff", "◷"),
        ("settings",      "Settings",      "Configure preferences",             MUTED,     "⚙"),
    ]

    def __init__(self, parent, controller) -> None:
        super().__init__(
            parent,
            controller,
            "PDF Toolkit Pro",
            "Local PDF workspace",
        )
        self.recent_preview_labels: list[ctk.CTkLabel] = []

        # --- Hero banner ---
        hero = ctk.CTkFrame(
            self, fg_color=PANEL_ALT, border_color=BORDER, border_width=1, corner_radius=14
        )
        hero.grid(row=2, column=0, sticky="ew", padx=2, pady=(0, 14))
        hero.grid_columnconfigure(0, weight=3)
        hero.grid_columnconfigure(1, weight=2)

        left = ctk.CTkFrame(hero, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        left.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            left,
            text="Open, preview, then export.",
            text_color=TEXT,
            font=ctk.CTkFont(size=24, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            left,
            text="Every operation writes to a new path — originals stay untouched.",
            text_color=MUTED,
            anchor="w",
            font=ctk.CTkFont(size=13),
        ).grid(row=1, column=0, sticky="ew", pady=(4, 18))

        action_row = ctk.CTkFrame(left, fg_color="transparent")
        action_row.grid(row=2, column=0, sticky="ew")
        action_row.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            action_row,
            text="Open PDF",
            height=42,
            fg_color=ACCENT_DARK,
            hover_color=ACCENT,
            text_color="#e8fdf9",
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=8,
            command=self.open_pdf,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(
            action_row,
            text="Merge Files",
            height=42,
            fg_color=SURFACE,
            hover_color="#36363e",
            text_color=TEXT,
            font=ctk.CTkFont(size=14),
            corner_radius=8,
            command=lambda: controller.show_view("merge"),
        ).grid(row=0, column=1, sticky="ew", padx=(8, 0))

        right = ctk.CTkFrame(hero, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(0, 20), pady=20)
        right.grid_columnconfigure(0, weight=1)

        pill_row = ctk.CTkFrame(right, fg_color="transparent")
        pill_row.grid(row=0, column=0, sticky="e", pady=(0, 14))
        for col, (pill_text, pill_color) in enumerate([
            ("Safe output", ACCENT_DARK),
            ("Preview",     "#1a4a6a"),
            ("Logs",        "#3a2a5a"),
        ]):
            InfoPill(pill_row, pill_text, pill_color).grid(row=0, column=col, padx=(8, 0))

        metrics = ctk.CTkFrame(right, fg_color="transparent")
        metrics.grid(row=1, column=0, sticky="ew")
        metrics.grid_columnconfigure((0, 1), weight=1)
        self.recent_metric = MetricTile(metrics, "Recent Files", "0", ACCENT)
        self.recent_metric.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.theme_metric = MetricTile(metrics, "Theme", controller.settings.theme.title(), WARM)
        self.theme_metric.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        # --- Tools + Recent split ---
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.grid(row=3, column=0, sticky="nsew", padx=2, pady=(0, 10))
        mid.grid_columnconfigure(0, weight=3)
        mid.grid_columnconfigure(1, weight=2)

        # Tools 2-column grid (left side)
        tools_area = ctk.CTkFrame(mid, fg_color="transparent")
        tools_area.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tools_area.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(
            tools_area,
            text="Tools",
            text_color=TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))

        for index, (view_key, title, detail, accent, icon) in enumerate(self.TOOLS):
            row = index // 2 + 1
            col = index % 2
            pad_x = (0, 6) if col == 0 else (6, 0)
            card = ToolCard(
                tools_area,
                title=title,
                detail=detail,
                button_text="Open",
                command=lambda key=view_key: controller.show_view(key),
                accent=accent,
                icon=icon,
            )
            card.grid(row=row, column=col, sticky="nsew", padx=pad_x, pady=6)

        # Recent files panel (right side)
        recent_card = Card(mid)
        recent_card.grid(row=0, column=1, sticky="nsew")
        recent_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            recent_card,
            text="Recent PDFs",
            text_color=TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))

        for row in range(1, 6):
            item = ctk.CTkLabel(
                recent_card,
                text="",
                text_color=MUTED,
                anchor="w",
                wraplength=300,
                font=ctk.CTkFont(size=12),
            )
            item.grid(row=row, column=0, sticky="ew", padx=16, pady=4)
            self.recent_preview_labels.append(item)

        ctk.CTkButton(
            recent_card,
            text="View All Recent Files",
            fg_color=SURFACE,
            hover_color="#36363e",
            text_color=TEXT,
            height=36,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            command=lambda: controller.show_view("recent"),
        ).grid(row=6, column=0, sticky="ew", padx=16, pady=(12, 16))

        self.refresh()

    def refresh(self) -> None:
        recent_paths = (
            self.controller.recent_files.load()
            if self.controller.settings.remember_recent_files
            else []
        )
        self.recent_metric.set_value(str(len(recent_paths)))
        self.theme_metric.set_value(self.controller.settings.theme.title())
        for lbl, path in zip(self.recent_preview_labels, recent_paths[:5], strict=False):
            lbl.configure(text=display_path(path, 46))
        for lbl in self.recent_preview_labels[len(recent_paths[:5]):]:
            lbl.configure(text="-")

    def open_pdf(self) -> None:
        path = select_pdf_file()
        if not path:
            return
        try:
            from app.utils.validators import validate_pdf_path
            validated = validate_pdf_path(path)
        except Exception as exc:
            messagebox.showerror("Cannot open PDF", str(exc))
            return
        self.controller.open_pdf_in_viewer(validated)
