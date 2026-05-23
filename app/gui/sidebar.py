"""Sidebar navigation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import customtkinter as ctk
from PIL import Image

from app.gui.components import ACCENT, ACCENT_DARK, BORDER, MUTED, PANEL, SIDEBAR, SUCCESS, TEXT, WARM
from app.services.file_service import project_root


class Sidebar(ctk.CTkFrame):
    """Application sidebar."""

    ITEMS: list[tuple[str, str | None, str | None]] = [
        ("Workspace", None, None),
        ("dashboard", "⊞  Dashboard", WARM),
        ("viewer", "◉  PDF Viewer", ACCENT),
        ("Tools", None, None),
        ("merge", "⊕  Merge PDFs", ACCENT),
        ("split", "⊟  Split PDF", "#6fb7ff"),
        ("extract_pages", "▣  Extract Pages", "#d6b36a"),
        ("delete_pages", "⊖  Delete Pages", "#e58f8f"),
        ("extract_text", "≡  Extract Text", "#b9a0ff"),
        ("compress", "⊙  Compress PDF", "#5cc889"),
        ("Library", None, None),
        ("metadata", "☰  Metadata", "#d6b36a"),
        ("recent", "◷  Recent Files", "#6fb7ff"),
        ("settings", "⚙  Settings", MUTED),
    ]

    def __init__(self, parent: Any, controller: Any) -> None:
        super().__init__(parent, fg_color=SIDEBAR, corner_radius=0, width=228)
        self.controller = controller
        self.buttons: dict[str, ctk.CTkButton] = {}
        self.rows: dict[str, ctk.CTkFrame] = {}
        self._active_key: str | None = None
        self.grid_columnconfigure(0, weight=1)

        # --- Brand section ---
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=16, pady=(22, 14))
        brand.grid_columnconfigure(1, weight=1)

        mark = ctk.CTkFrame(brand, width=40, height=40, fg_color=ACCENT_DARK, corner_radius=10)
        mark.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 12))
        mark.grid_propagate(False)
        self._brand_image = self._load_brand_image()
        if self._brand_image is not None:
            ctk.CTkLabel(mark, text="", image=self._brand_image).place(
                relx=0.5, rely=0.5, anchor="center"
            )
        else:
            ctk.CTkLabel(
                mark,
                text="P",
                font=ctk.CTkFont(size=19, weight="bold"),
                text_color=ACCENT,
            ).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            brand,
            text="PDF Toolkit Pro",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT,
            anchor="w",
        ).grid(row=0, column=1, sticky="ew")
        ctk.CTkLabel(
            brand,
            text="Secure workspace",
            text_color=MUTED,
            anchor="w",
            font=ctk.CTkFont(size=11),
        ).grid(row=1, column=1, sticky="ew", pady=(1, 0))

        # Separator under brand
        ctk.CTkFrame(self, height=1, fg_color=BORDER, corner_radius=0).grid(
            row=1, column=0, sticky="ew", padx=12, pady=(0, 4)
        )

        # --- Navigation items ---
        row = 2
        for key, text, accent in self.ITEMS:
            if text is None:
                # Section header
                ctk.CTkLabel(
                    self,
                    text=key.upper(),
                    text_color=MUTED,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    anchor="w",
                ).grid(row=row, column=0, sticky="ew", padx=20, pady=(14, 4))
                row += 1
                continue

            # Container holds the left indicator strip + button
            container = ctk.CTkFrame(self, fg_color="transparent", corner_radius=8)
            container.grid(row=row, column=0, sticky="ew", padx=8, pady=1)
            container.grid_columnconfigure(1, weight=1)

            indicator = ctk.CTkFrame(
                container, width=3, height=34, fg_color="transparent", corner_radius=999
            )
            indicator.grid(row=0, column=0, sticky="nsw", padx=(2, 6), pady=3)
            indicator.grid_propagate(False)

            button = ctk.CTkButton(
                container,
                text=text,
                anchor="w",
                height=36,
                corner_radius=8,
                fg_color="transparent",
                hover_color=PANEL,
                text_color=MUTED,
                font=ctk.CTkFont(size=13),
                command=lambda vk=key: controller.show_view(vk),
            )
            button.grid(row=0, column=1, sticky="ew", padx=(0, 4))

            self.rows[key] = indicator
            self.buttons[key] = button
            row += 1

        # --- Spacer row pushes footer to bottom ---
        self.grid_rowconfigure(row, weight=1)
        row += 1

        # --- Footer ---
        footer = ctk.CTkFrame(self, fg_color=PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        footer.grid(row=row, column=0, sticky="sew", padx=10, pady=(8, 14))
        footer.grid_columnconfigure(0, weight=1)

        status_row = ctk.CTkFrame(footer, fg_color="transparent")
        status_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))
        status_row.grid_columnconfigure(1, weight=1)

        ctk.CTkFrame(status_row, width=8, height=8, fg_color=SUCCESS, corner_radius=999).grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        ctk.CTkLabel(
            status_row,
            text="Local workspace",
            text_color=TEXT,
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).grid(row=0, column=1, sticky="ew")

        ctk.CTkLabel(
            footer,
            text="Originals stay untouched",
            text_color=MUTED,
            anchor="w",
            font=ctk.CTkFont(size=11),
        ).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))

    def set_active(self, key: str) -> None:
        self._active_key = key
        for item_key, button in self.buttons.items():
            if item_key == key:
                button.configure(
                    fg_color=ACCENT_DARK,
                    text_color="#ffffff",
                    font=ctk.CTkFont(size=13, weight="bold"),
                )
                self.rows[item_key].configure(fg_color=ACCENT)
            else:
                button.configure(
                    fg_color="transparent",
                    text_color=MUTED,
                    font=ctk.CTkFont(size=13),
                )
                self.rows[item_key].configure(fg_color="transparent")

    def active_key(self) -> str | None:
        return self._active_key

    @staticmethod
    def _load_brand_image() -> ctk.CTkImage | None:
        candidates = [
            project_root() / "assets" / "icons" / "pdf_toolkit_pro.png",
            Path(__file__).resolve().parents[2] / "assets" / "icons" / "pdf_toolkit_pro.png",
        ]
        for candidate in candidates:
            if candidate.exists():
                try:
                    img = Image.open(candidate)
                    return ctk.CTkImage(light_image=img, dark_image=img, size=(28, 28))
                except Exception:
                    continue
        return None
