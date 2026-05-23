"""Main CustomTkinter window for PDF Toolkit Pro."""

from __future__ import annotations

import os
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from tkinter import messagebox
from typing import Any

import customtkinter as ctk

from app.core.result import PDFOperationResult
from app.exceptions.pdf_toolkit_exception import PDFToolkitError
from app.gui.components import ACCENT, BG, BORDER, DANGER, MUTED, PANEL, PANEL_ALT, SUCCESS, SURFACE, TEXT
from app.gui.compress_view import CompressView
from app.gui.dashboard_view import DashboardView
from app.gui.delete_pages_view import DeletePagesView
from app.gui.extract_pages_view import ExtractPagesView
from app.gui.extract_text_view import ExtractTextView
from app.gui.merge_view import MergeView
from app.gui.metadata_view import MetadataView
from app.gui.pdf_viewer_view import PDFViewerView
from app.gui.recent_files_view import RecentFilesView
from app.gui.settings_view import SettingsView
from app.gui.sidebar import Sidebar
from app.gui.split_view import SplitView
from app.services.file_service import open_folder, resolve_default_output_folder
from app.services.log_service import ActivityLogService
from app.services.recent_files_service import RecentFilesService
from app.services.settings_service import SettingsService
from app.utils.threading_utils import run_in_thread

ProgressCallback = Callable[[float, str], None]
Worker = Callable[[ProgressCallback], Any]


class MainWindow(ctk.CTk):
    """Top-level application window and controller."""

    def __init__(self) -> None:
        self.settings_service = SettingsService()
        self.settings = self.settings_service.load()
        ctk.set_appearance_mode(self.settings.theme)
        ctk.set_default_color_theme("blue")

        super().__init__()
        self.title("PDF Toolkit Pro")
        self.minsize(1040, 720)
        saved_geometry = (self.settings.window_geometry or "").strip()
        self.geometry(saved_geometry if saved_geometry else "1180x820")
        self.configure(fg_color=BG)
        self.busy = False
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._apply_window_icon()

        self.recent_files = RecentFilesService()
        self.log_service = ActivityLogService()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = Sidebar(self, self)
        self.sidebar.grid(row=0, column=0, sticky="nsw")

        main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)

        self.content = ctk.CTkScrollableFrame(main, fg_color="transparent")
        self.content.grid(row=0, column=0, sticky="nsew", padx=24, pady=(24, 10))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.views: dict[str, ctk.CTkFrame] = {
            "dashboard": DashboardView(self.content, self),
            "viewer": PDFViewerView(self.content, self),
            "merge": MergeView(self.content, self),
            "split": SplitView(self.content, self),
            "extract_pages": ExtractPagesView(self.content, self),
            "delete_pages": DeletePagesView(self.content, self),
            "extract_text": ExtractTextView(self.content, self),
            "compress": CompressView(self.content, self),
            "metadata": MetadataView(self.content, self),
            "recent": RecentFilesView(self.content, self),
            "settings": SettingsView(self.content, self),
        }
        for view in self.views.values():
            view.grid(row=0, column=0, sticky="nsew")
            view.grid_remove()

        status = ctk.CTkFrame(main, fg_color=PANEL, corner_radius=12, border_color=BORDER, border_width=1)
        status.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 10))
        status.grid_columnconfigure(1, weight=2)
        status.grid_columnconfigure(2, weight=3)
        self.status_indicator = ctk.CTkFrame(status, width=4, height=42, fg_color=MUTED, corner_radius=999)
        self.status_indicator.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(14, 10), pady=12)
        ctk.CTkLabel(
            status,
            text="Status",
            text_color=TEXT,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=1, sticky="ew", pady=(10, 0))
        self.status_label = ctk.CTkLabel(status, text="Ready", text_color=MUTED, anchor="w")
        self.status_label.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        self.progress = ctk.CTkProgressBar(status)
        self.progress.grid(row=0, column=2, rowspan=2, sticky="ew", padx=16, pady=20)
        self.progress.set(0)

        log_panel = ctk.CTkFrame(main, fg_color=PANEL, corner_radius=12, border_color=BORDER, border_width=1)
        log_panel.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 20))
        log_panel.grid_columnconfigure(0, weight=1)
        log_header = ctk.CTkFrame(log_panel, fg_color="transparent")
        log_header.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        log_header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            log_header,
            text="Activity Log",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(
            log_header,
            text="Clear",
            width=72,
            height=28,
            fg_color=SURFACE,
            hover_color="#343137",
            command=self.clear_activity_log,
        ).grid(row=0, column=1, sticky="e")
        ctk.CTkButton(
            log_header,
            text="Open File",
            width=86,
            height=28,
            fg_color=SURFACE,
            hover_color="#343137",
            command=self.open_activity_log_file,
        ).grid(row=0, column=2, sticky="e", padx=(8, 0))
        self.activity_log = ctk.CTkTextbox(log_panel, height=105)
        self.activity_log.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        self.activity_log.configure(
            state="disabled",
            fg_color=PANEL_ALT,
            border_color=BORDER,
            border_width=1,
            text_color=TEXT,
        )
        self.log_service.subscribe(self.append_log)
        self.load_existing_activity_log()

        self._bind_shortcuts()
        self.show_view("dashboard")
        self.log_service.info("Application started")

    def _bind_shortcuts(self) -> None:
        nav_keys = [
            "dashboard", "viewer", "merge", "split", "extract_pages",
            "delete_pages", "extract_text", "compress", "metadata",
        ]
        for index, key in enumerate(nav_keys, start=1):
            self.bind_all(f"<Control-Key-{index}>", lambda _e, k=key: self.show_view(k))
        self.bind_all("<Control-Key-0>", lambda _e: self.show_view("recent"))
        self.bind_all("<Control-comma>", lambda _e: self.show_view("settings"))
        self.bind_all("<Control-o>", lambda _e: self._shortcut_open_pdf())
        self.bind_all("<Control-O>", lambda _e: self._shortcut_open_pdf())
        self.bind_all("<Control-q>", lambda _e: self.on_close())
        self.bind_all("<Control-Q>", lambda _e: self.on_close())
        self.bind_all("<Control-l>", lambda _e: self.activity_log.focus_set())
        self.bind_all("<F5>", lambda _e: self._refresh_current_view())
        self.bind_all("<Left>", lambda e: self._viewer_shortcut("previous", e))
        self.bind_all("<Right>", lambda e: self._viewer_shortcut("next", e))

    def _shortcut_open_pdf(self) -> None:
        from app.gui.components import select_pdf_file
        path = select_pdf_file()
        if path:
            self.open_pdf_in_viewer(path)

    def _refresh_current_view(self) -> None:
        active = self.sidebar.active_key()
        if active and active in self.views:
            view = self.views[active]
            if hasattr(view, "refresh"):
                view.refresh()

    def _apply_window_icon(self) -> None:
        candidates = [
            Path(__file__).resolve().parents[2] / "assets" / "icons" / "pdf_toolkit_pro.ico",
        ]
        for candidate in candidates:
            if candidate.exists():
                try:
                    self.iconbitmap(str(candidate))
                    return
                except Exception:
                    continue

    def on_close(self) -> None:
        try:
            self.update_idletasks()
            geometry = self.geometry()
            if geometry and "x" in geometry and self.settings.window_geometry != geometry:
                self.settings.window_geometry = geometry
                self.settings_service.save(self.settings)
        except Exception as exc:
            self.log_service.warning(f"Could not save window geometry: {exc}")
        for view in self.views.values():
            if hasattr(view, "cleanup"):
                try:
                    view.cleanup()
                except Exception:
                    pass
        self.destroy()

    def _viewer_shortcut(self, action: str, event) -> None:
        # Don't intercept arrow keys in text widgets
        widget_class = getattr(event.widget, "winfo_class", lambda: "")()
        if widget_class in {"Entry", "Text", "TEntry", "CTkEntry", "TCombobox"}:
            return
        viewer = self.views.get("viewer")
        if not viewer:
            return
        if action == "previous" and hasattr(viewer, "previous_page"):
            viewer.previous_page()
        elif action == "next" and hasattr(viewer, "next_page"):
            viewer.next_page()

    def default_output_folder(self) -> Path:
        return resolve_default_output_folder(self.settings.default_output_folder)

    def add_recent(self, path: Path) -> None:
        if not self.settings.remember_recent_files:
            return
        self.recent_files.add(path)
        recent_view = self.views.get("recent")
        if recent_view and hasattr(recent_view, "refresh"):
            recent_view.refresh()

    def show_view(self, key: str) -> None:
        if key not in self.views:
            return
        for view in self.views.values():
            view.grid_remove()
        selected = self.views[key]
        if hasattr(selected, "refresh"):
            selected.refresh()
        selected.grid(row=0, column=0, sticky="nsew")
        self.sidebar.set_active(key)

    def open_pdf_in_viewer(self, path: Path) -> None:
        viewer = self.views.get("viewer")
        if viewer and hasattr(viewer, "open_pdf"):
            self.show_view("viewer")
            viewer.open_pdf(path)

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.status_indicator.configure(fg_color=ACCENT if busy else MUTED)
        for view in self.views.values():
            if hasattr(view, "set_busy"):
                view.set_busy(busy)

    def append_log(self, level: str, message: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        line = f"[{timestamp}] {level:<7} {message}\n"

        def insert() -> None:
            self.activity_log.configure(state="normal")
            self.activity_log.insert("end", line)
            self.activity_log.see("end")
            self.activity_log.configure(state="disabled")

        self.after(0, insert)

    def clear_activity_log(self) -> None:
        self.activity_log.configure(state="normal")
        self.activity_log.delete("1.0", "end")
        self.activity_log.configure(state="disabled")

    def load_existing_activity_log(self) -> None:
        lines = self.log_service.recent_lines()
        if not lines:
            return
        self.activity_log.configure(state="normal")
        self.activity_log.insert("end", "\n".join(lines) + "\n")
        self.activity_log.see("end")
        self.activity_log.configure(state="disabled")

    def open_activity_log_file(self) -> None:
        try:
            if os.name == "nt":
                os.startfile(str(self.log_service.log_path))  # type: ignore[attr-defined]
            else:
                open_folder(self.log_service.log_path.parent)
        except Exception as exc:
            messagebox.showerror("Could not open log file", str(exc))

    def apply_settings(self, settings) -> None:
        self.settings = settings
        ctk.set_appearance_mode(settings.theme)
        self.log_service.info(f"Settings saved. Theme: {settings.theme}")
        for view in self.views.values():
            if hasattr(view, "refresh"):
                view.refresh()

    def update_progress(self, value: float, message: str) -> None:
        self.progress.set(max(0.0, min(1.0, value)))
        self.status_label.configure(text=message)

    def run_task(
        self,
        title: str,
        worker: Worker,
        *,
        on_success: Callable[[Any], None] | None = None,
        on_failure: Callable[[Exception], None] | None = None,
    ) -> None:
        if self.busy:
            messagebox.showwarning("Operation in progress", "Wait for the current operation to finish.")
            return

        self.set_busy(True)
        self.progress.set(0)
        self.status_label.configure(text=f"{title} started")
        self.log_service.info(f"{title} started")

        def progress(value: float, message: str) -> None:
            self.after(0, lambda: self.update_progress(value, message))

        def execute() -> None:
            try:
                payload = worker(progress)
            except Exception as exc:
                self.after(0, lambda exc=exc: self.handle_failure(title, exc, on_failure))
                return
            self.after(0, lambda: self.handle_success(title, payload, on_success))

        run_in_thread(execute)

    def handle_success(
        self,
        title: str,
        payload: Any,
        on_success: Callable[[Any], None] | None,
    ) -> None:
        self.set_busy(False)
        self.progress.set(1)
        self.status_indicator.configure(fg_color=SUCCESS)
        self.after(3000, lambda: self.status_indicator.configure(fg_color=MUTED))
        result = self._operation_result(payload)
        if on_success:
            on_success(payload)

        if result:
            self.status_label.configure(text=result.message)
            self.log_service.info(f"{title} completed: {result.message}")
            self.log_service.info(f"Files processed: {result.files_processed}")
            self.log_service.info(f"Pages processed: {result.pages_processed}")
            for output_path in result.output_paths:
                self.log_service.info(f"Output path: {output_path}")
            self._auto_open_output_folders(result.output_paths)
            details = "\n".join(str(path) for path in result.output_paths[:4])
            if len(result.output_paths) > 4:
                details += f"\n...and {len(result.output_paths) - 4} more files"
            messagebox.showinfo("Operation completed", f"{result.message}\n\n{details}")
        else:
            self.status_label.configure(text=f"{title} completed")
            self.log_service.info(f"{title} completed")
            messagebox.showinfo("Operation completed", f"{title} completed.")

    def handle_failure(
        self,
        title: str,
        exc: Exception,
        on_failure: Callable[[Exception], None] | None = None,
    ) -> None:
        self.set_busy(False)
        self.progress.set(0)
        self.status_indicator.configure(fg_color=DANGER)
        self.after(4000, lambda: self.status_indicator.configure(fg_color=MUTED))
        message = str(exc) or "Unexpected error"
        self.status_label.configure(text=f"{title} failed")
        self.log_service.error(f"{title} failed: {message}")
        if not isinstance(exc, PDFToolkitError):
            self.log_service.error(traceback.format_exc())
        if on_failure:
            try:
                on_failure(exc)
            except Exception as cb_exc:
                self.log_service.error(f"on_failure callback raised: {cb_exc}")
        messagebox.showerror("Operation failed", message)

    def _operation_result(self, payload: Any) -> PDFOperationResult | None:
        if isinstance(payload, PDFOperationResult):
            return payload
        if isinstance(payload, tuple) and payload and isinstance(payload[0], PDFOperationResult):
            return payload[0]
        return None

    def _auto_open_output_folders(self, output_paths: list[Path]) -> None:
        if not self.settings.auto_open_output_folder:
            return
        opened: set[Path] = set()
        for output_path in output_paths:
            folder = output_path.parent
            if folder in opened:
                continue
            try:
                open_folder(folder)
                opened.add(folder)
            except Exception as exc:
                self.log_service.warning(f"Could not open output folder: {exc}")
