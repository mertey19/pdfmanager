"""Settings view."""

from __future__ import annotations

from tkinter import messagebox

import customtkinter as ctk

from app.gui.components import Card, SURFACE, ToolView, label, muted_label, select_output_folder
from app.services.file_service import open_folder
from app.services.settings_service import AppSettings


class SettingsView(ToolView):
    """UI for persistent application settings."""

    def __init__(self, parent, controller) -> None:
        super().__init__(parent, controller, "Settings", "Application preferences.")
        self.theme_var = ctk.StringVar(value=controller.settings.theme)
        self.auto_open_var = ctk.BooleanVar(value=controller.settings.auto_open_output_folder)
        self.safe_name_var = ctk.BooleanVar(value=controller.settings.safe_filename_mode)
        self.remember_var = ctk.BooleanVar(value=controller.settings.remember_recent_files)

        card = Card(self)
        card.grid(row=2, column=0, sticky="ew", padx=4, pady=4)
        card.grid_columnconfigure(0, weight=1)

        label(card, "Default output folder", 0, padx=18, pady=(16, 6))
        folder_row = ctk.CTkFrame(card, fg_color="transparent")
        folder_row.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))
        folder_row.grid_columnconfigure(0, weight=1)
        self.folder_entry = ctk.CTkEntry(folder_row)
        self.folder_entry.insert(0, controller.settings.default_output_folder)
        self.folder_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(folder_row, text="Browse", width=96, command=self.browse_folder).grid(
            row=0, column=1
        )

        label(card, "Theme", 2, padx=18, pady=(0, 6))
        ctk.CTkOptionMenu(card, values=["dark", "light"], variable=self.theme_var).grid(
            row=3, column=0, sticky="ew", padx=18, pady=(0, 16)
        )
        ctk.CTkSwitch(
            card,
            text="Auto-open output folder",
            variable=self.auto_open_var,
        ).grid(row=4, column=0, sticky="w", padx=18, pady=8)
        ctk.CTkSwitch(
            card,
            text="Safe filename mode",
            variable=self.safe_name_var,
        ).grid(row=5, column=0, sticky="w", padx=18, pady=8)
        ctk.CTkSwitch(
            card,
            text="Remember recent files",
            variable=self.remember_var,
        ).grid(row=6, column=0, sticky="w", padx=18, pady=(8, 18))

        log_card = Card(self)
        log_card.grid(row=3, column=0, sticky="ew", padx=4, pady=(12, 4))
        log_card.grid_columnconfigure(0, weight=1)
        label(log_card, "Log file", 0, padx=18, pady=(16, 6))
        self.log_path_label = muted_label(log_card, str(controller.log_service.log_path), 1, padx=18, pady=(0, 12))
        self.log_path_label.configure(wraplength=740)
        log_buttons = ctk.CTkFrame(log_card, fg_color="transparent")
        log_buttons.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        log_buttons.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            log_buttons,
            text="Open Log Folder",
            fg_color=SURFACE,
            hover_color="#36363e",
            command=self.open_log_folder,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(
            log_buttons,
            text="Clear Log File",
            fg_color=SURFACE,
            hover_color="#36363e",
            command=self.clear_log_file,
        ).grid(row=0, column=1, sticky="ew", padx=(8, 0))

        self.register_action(ctk.CTkButton(self, text="Save Settings", height=42, command=self.save)).grid(
            row=4, column=0, sticky="ew", padx=4, pady=(14, 0)
        )

    def browse_folder(self) -> None:
        folder = select_output_folder(self.folder_entry.get())
        if folder:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, str(folder))

    def save(self) -> None:
        settings = AppSettings(
            default_output_folder=self.folder_entry.get().strip(),
            theme=self.theme_var.get(),
            auto_open_output_folder=self.auto_open_var.get(),
            safe_filename_mode=self.safe_name_var.get(),
            remember_recent_files=self.remember_var.get(),
        )
        self.controller.settings_service.save(settings)
        self.controller.apply_settings(settings)
        messagebox.showinfo("Settings saved", "Settings were saved.")

    def open_log_folder(self) -> None:
        try:
            open_folder(self.controller.log_service.log_path.parent)
        except Exception as exc:
            messagebox.showerror("Could not open log folder", str(exc))

    def clear_log_file(self) -> None:
        confirmed = messagebox.askyesno("Clear log file", "Clear the saved app log file?")
        if not confirmed:
            return
        self.controller.log_service.clear_file()
        self.controller.clear_activity_log()
        self.controller.log_service.info("Activity log file cleared")
        messagebox.showinfo("Log cleared", "The saved app log file was cleared.")
