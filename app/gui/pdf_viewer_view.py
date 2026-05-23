"""In-app PDF viewer."""

from __future__ import annotations

import time
from pathlib import Path
from tkinter import messagebox
from typing import Any

import customtkinter as ctk

from app.core.metadata_reader import read_pdf_metadata
from app.core.pdf_renderer import PDFPreviewInfo, PDFSearchResult, PDFSession
from app.exceptions.pdf_toolkit_exception import PDFToolkitError
from app.gui.components import (
    ACCENT,
    ACCENT_DARK,
    BORDER,
    Card,
    EmptyState,
    InfoPill,
    MUTED,
    PANEL_ALT,
    SURFACE,
    TEXT,
    TextListBox,
    ToolView,
    label,
    muted_label,
    select_pdf_file,
)
from app.utils.formatters import display_path
from app.utils.threading_utils import run_in_thread


class PDFViewerView(ToolView):
    """Render PDF pages directly inside the application."""

    ZOOM_VALUES: dict[str, float | str] = {
        "Fit Page": "fit_page",
        "Fit Width": "fit_width",
        "75%": 0.9,
        "100%": 1.2,
        "125%": 1.5,
        "150%": 1.8,
        "200%": 2.4,
    }

    def __init__(self, parent: Any, controller: Any) -> None:
        super().__init__(
            parent,
            controller,
            "PDF Viewer",
            "Inspect pages visually before running PDF operations.",
        )
        self.pdf_path: Path | None = None
        self.preview_info: PDFPreviewInfo | None = None
        self.session: PDFSession | None = None
        self.current_page_index = 0
        self.render_request_id = 0
        self.rotation_degrees = 0
        self.page_image: ctk.CTkImage | None = None
        self.syncing_page_list = False
        self.resize_after_id: str | None = None
        self.last_fit_viewport_size = (0, 0)
        self.active_render_signature: tuple[Any, ...] | None = None
        self.completed_render_signature: tuple[Any, ...] | None = None
        self.render_started_at: float | None = None
        self.render_progress_after_id: str | None = None
        self.render_watchdog_after_id: str | None = None
        self.search_request_id = 0
        self.search_results: list[PDFSearchResult] = []
        self.search_result_index = 0
        self.syncing_search_list = False
        self.grid_rowconfigure(3, weight=1)

        self._build_toolbar()
        self._build_body()

    def _build_toolbar(self) -> None:
        toolbar = Card(self)
        toolbar.grid(row=2, column=0, sticky="ew", padx=2, pady=(0, 12))
        toolbar.grid_columnconfigure(0, weight=1)

        file_row = ctk.CTkFrame(toolbar, fg_color="transparent")
        file_row.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        file_row.grid_columnconfigure(0, weight=1)
        self.file_label = ctk.CTkLabel(
            file_row,
            text="No PDF selected",
            text_color=TEXT,
            anchor="w",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.file_label.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.page_count_pill = InfoPill(file_row, "0 pages", ACCENT_DARK)
        self.page_count_pill.grid(row=0, column=1, sticky="e", padx=(0, 10))
        self.register_action(
            ctk.CTkButton(
                file_row,
                text="Open PDF",
                width=124,
                height=36,
                fg_color=ACCENT_DARK,
                hover_color=ACCENT,
                command=self.choose_pdf,
            )
        ).grid(row=0, column=2, sticky="e")

        controls = ctk.CTkFrame(toolbar, fg_color="transparent")
        controls.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        controls.grid_columnconfigure(7, weight=1)

        self.register_action(
            ctk.CTkButton(
                controls, text="Previous", width=92, height=34,
                fg_color=SURFACE, hover_color="#36363e",
                command=self.previous_page,
            )
        ).grid(row=0, column=0, padx=(0, 8))
        self.register_action(
            ctk.CTkButton(
                controls, text="Next", width=78, height=34,
                fg_color=SURFACE, hover_color="#36363e",
                command=self.next_page,
            )
        ).grid(row=0, column=1, padx=(0, 12))

        self.page_entry = ctk.CTkEntry(controls, width=70, height=34, justify="center")
        self.page_entry.insert(0, "1")
        self.page_entry.bind("<Return>", lambda _event: self.go_to_page())
        self.page_entry.grid(row=0, column=2, padx=(0, 8))
        self.page_position_label = ctk.CTkLabel(controls, text="/ 0", text_color=MUTED)
        self.page_position_label.grid(row=0, column=3, padx=(0, 12))
        self.register_action(
            ctk.CTkButton(
                controls, text="Go", width=54, height=34,
                fg_color=SURFACE, hover_color="#36363e",
                command=self.go_to_page,
            )
        ).grid(row=0, column=4, padx=(0, 14))

        self.register_action(
            ctk.CTkButton(
                controls, text="Rotate Left", width=92, height=34,
                fg_color=SURFACE, hover_color="#36363e",
                command=lambda: self.rotate_page(-90),
            )
        ).grid(row=0, column=5, padx=(0, 8))
        self.register_action(
            ctk.CTkButton(
                controls, text="Rotate Right", width=98, height=34,
                fg_color=SURFACE, hover_color="#36363e",
                command=lambda: self.rotate_page(90),
            )
        ).grid(row=0, column=6, padx=(0, 12))

        self.page_render_label = ctk.CTkLabel(controls, text="Ready", text_color=MUTED, anchor="w")
        self.page_render_label.grid(row=0, column=7, sticky="ew", padx=(0, 12))
        self.zoom_segment = ctk.CTkSegmentedButton(
            controls,
            values=list(self.ZOOM_VALUES.keys()),
            command=lambda _value: self.render_current_page(),
        )
        self.zoom_segment.set("Fit Page")
        self.zoom_segment.grid(row=0, column=8, sticky="e")

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew", padx=2, pady=0)
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_columnconfigure(2, weight=0)
        body.grid_rowconfigure(0, weight=1)

        pages_card = Card(body, width=178)
        pages_card.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        pages_card.grid_propagate(False)
        pages_card.grid_columnconfigure(0, weight=1)
        pages_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            pages_card,
            text="Pages",
            text_color=TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        self.page_list = TextListBox(pages_card, height=24)
        self.page_list.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.page_list.listbox.bind("<<ListboxSelect>>", lambda _event: self.on_page_selected())

        viewer_card = Card(body)
        viewer_card.grid(row=0, column=1, sticky="nsew", padx=(0, 12))
        viewer_card.grid_columnconfigure(0, weight=1)
        viewer_card.grid_rowconfigure(1, weight=1)
        viewer_header = ctk.CTkFrame(viewer_card, fg_color="transparent")
        viewer_header.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        viewer_header.grid_columnconfigure(0, weight=1)
        self.viewer_title = ctk.CTkLabel(
            viewer_header,
            text="Preview",
            text_color=TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        self.viewer_title.grid(row=0, column=0, sticky="ew")
        self.page_size_label = ctk.CTkLabel(viewer_header, text="", text_color=MUTED, anchor="e")
        self.page_size_label.grid(row=0, column=1, sticky="e")

        self.viewer_frame = ctk.CTkScrollableFrame(
            viewer_card,
            fg_color=PANEL_ALT,
            corner_radius=10,
            border_color=BORDER,
            border_width=1,
            height=610,
        )
        self.viewer_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.viewer_frame.grid_columnconfigure(0, weight=1)
        self.viewer_frame.bind("<Configure>", self.schedule_fit_rerender)
        self.empty_state = EmptyState(
            self.viewer_frame,
            "Open a PDF to preview pages",
            "Use Fit Page to see the whole page, or Fit Width for a reading view.",
            icon="PDF",
        )
        self.empty_state.grid(row=0, column=0, sticky="ew", padx=26, pady=90)
        self.page_shell = ctk.CTkFrame(self.viewer_frame, fg_color="#f7f4ef", corner_radius=8)
        self.page_shell.grid_columnconfigure(0, weight=1)
        self.image_label = ctk.CTkLabel(
            self.page_shell,
            text="",
            fg_color="#f7f4ef",
            text_color="#222222",
        )
        self.image_label.grid(row=0, column=0, padx=10, pady=10)

        details = Card(body, width=270)
        details.grid(row=0, column=2, sticky="ns")
        details.grid_propagate(False)
        details.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            details,
            text="Document",
            text_color=TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 4))
        self.path_label = muted_label(details, "", 1, padx=16, pady=(0, 12))
        self.path_label.configure(wraplength=235)

        self.detail_labels: dict[str, ctk.CTkLabel] = {}
        for row, (title, key) in enumerate(
            [
                ("Size", "file_size"),
                ("Pages", "total_page_count"),
                ("Title", "title"),
                ("Author", "author"),
                ("Encrypted", "encrypted"),
            ],
            start=1,
        ):
            label(details, title, row * 2, padx=16, pady=(8, 0))
            value = muted_label(details, "-", row * 2 + 1, padx=16, pady=(0, 2))
            value.configure(wraplength=235)
            self.detail_labels[key] = value

        ctk.CTkFrame(details, height=1, fg_color=BORDER).grid(
            row=12, column=0, sticky="ew", padx=16, pady=(18, 12)
        )
        ctk.CTkLabel(
            details,
            text="Quick actions",
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=13, column=0, sticky="ew", padx=16, pady=(0, 8))
        for row, (text, view_key) in enumerate(
            [
                ("View Metadata", "metadata"),
                ("Extract Pages", "extract_pages"),
                ("Extract Text", "extract_text"),
            ],
            start=14,
        ):
            ctk.CTkButton(
                details,
                text=text,
                height=34,
                fg_color=SURFACE,
                hover_color="#36363e",
                command=lambda key=view_key: self.controller.show_view(key),
            ).grid(row=row, column=0, sticky="ew", padx=16, pady=4)

        ctk.CTkFrame(details, height=1, fg_color=BORDER).grid(
            row=17, column=0, sticky="ew", padx=16, pady=(18, 12)
        )
        ctk.CTkLabel(
            details,
            text="Search text",
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=18, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.search_entry = ctk.CTkEntry(
            details,
            height=34,
            placeholder_text="Find in PDF",
            fg_color=PANEL_ALT,
            border_color=BORDER,
        )
        self.search_entry.grid(row=19, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.search_entry.bind("<Return>", lambda _event: self.search_document())

        search_buttons = ctk.CTkFrame(details, fg_color="transparent")
        search_buttons.grid(row=20, column=0, sticky="ew", padx=16, pady=(0, 8))
        search_buttons.grid_columnconfigure((0, 1), weight=1)
        self.register_action(
            ctk.CTkButton(
                search_buttons,
                text="Search",
                height=32,
                fg_color=ACCENT_DARK,
                hover_color=ACCENT,
                command=self.search_document,
            )
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.register_action(
            ctk.CTkButton(
                search_buttons,
                text="Next",
                height=32,
                fg_color=SURFACE,
                hover_color="#36363e",
                command=self.next_search_result,
            )
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self.search_status_label = muted_label(details, "No search yet", 21, padx=16, pady=(0, 8))
        self.search_status_label.configure(wraplength=235)
        self.search_results_list = TextListBox(details, height=5)
        self.search_results_list.grid(row=22, column=0, sticky="ew", padx=16, pady=(0, 16))
        self.search_results_list.listbox.bind(
            "<<ListboxSelect>>", lambda _event: self.on_search_result_selected()
        )

    def choose_pdf(self) -> None:
        path = select_pdf_file()
        if not path:
            return
        self.open_pdf(path)

    def open_pdf(self, path: Path) -> None:
        try:
            new_session = PDFSession(path)
            metadata = read_pdf_metadata(path)
        except PDFToolkitError as exc:
            messagebox.showerror("Cannot preview PDF", str(exc))
            return

        # Swap in the new session, releasing the old document file handle.
        old_session = self.session
        self.session = new_session
        self.preview_info = PDFPreviewInfo(
            path=new_session.path,
            page_count=new_session.page_count,
            title=new_session.title,
            is_encrypted=False,
        )
        if old_session is not None:
            old_session.close()

        self.pdf_path = path
        self.current_page_index = 0
        self.rotation_degrees = 0
        self.active_render_signature = None
        self.completed_render_signature = None
        self.clear_search_results()
        self.zoom_segment.set("Fit Page")
        self.controller.add_recent(path)
        self.file_label.configure(text=path.name)
        self.viewer_title.configure(text=path.name)
        self.path_label.configure(text=display_path(path, 68))
        self.page_count_pill.set_text(f"{self.preview_info.page_count} pages")
        self.page_position_label.configure(text=f"/ {self.preview_info.page_count}")
        self.page_list.set_items([f"Page {page}" for page in range(1, self.preview_info.page_count + 1)])
        self.sync_page_controls()

        for key, widget in self.detail_labels.items():
            value = metadata.get(key, "")
            if isinstance(value, bool):
                value = "Yes" if value else "No"
            widget.configure(text=str(value) if value else "-")

        # Defer the first render until tkinter has actually laid the viewer
        # out. Otherwise winfo_width() returns 1, we'd render at a fallback
        # size, then immediately re-render once the Configure event fires —
        # paying for the same page twice. update_idletasks() forces a layout
        # pass first so the first render uses the real viewport size.
        self.update_idletasks()
        self.last_fit_viewport_size = (
            self.viewer_frame.winfo_width(),
            self.viewer_frame.winfo_height(),
        )
        self.render_current_page()

    def clear_search_results(self) -> None:
        """Reset search state when a new document is opened."""

        self.search_request_id += 1
        self.search_results = []
        self.search_result_index = 0
        self.syncing_search_list = True
        self.search_results_list.clear()
        self.syncing_search_list = False
        self.search_status_label.configure(text="No search yet")

    def search_document(self) -> None:
        if not self.session or not self.preview_info:
            messagebox.showinfo("Search PDF", "Open a PDF before searching.")
            return

        query = self.search_entry.get().strip()
        if not query:
            messagebox.showerror("Search PDF", "Enter text to search.")
            return

        self.search_request_id += 1
        request_id = self.search_request_id
        active_session = self.session
        started_at = time.monotonic()
        self.search_results = []
        self.search_result_index = 0
        self.search_status_label.configure(text="Searching...")
        self.search_results_list.set_items(["Searching..."])
        self.controller.update_progress(0.15, "Searching PDF text")

        def worker() -> None:
            try:
                results = active_session.search_text(query)
            except Exception as exc:
                self.controller.after(
                    0,
                    lambda exc=exc: self.search_failed(request_id, exc),
                )
                return
            elapsed = time.monotonic() - started_at
            self.controller.after(
                0,
                lambda results=results, elapsed=elapsed: self.search_finished(
                    request_id, active_session, query, results, elapsed
                ),
            )

        run_in_thread(worker)

    def search_finished(
        self,
        request_id: int,
        session: PDFSession,
        query: str,
        results: list[PDFSearchResult],
        elapsed: float,
    ) -> None:
        if request_id != self.search_request_id or self.session is not session:
            return

        self.search_results = results
        self.search_result_index = 0
        if not results:
            self.search_results_list.clear()
            self.search_status_label.configure(text=f"No matches for '{query}'")
            self.controller.update_progress(0, "No search matches")
            return

        total_matches = sum(result.occurrences for result in results)
        self.search_status_label.configure(
            text=f"{total_matches} matches on {len(results)} pages ({elapsed:.2f}s)"
        )
        self.search_results_list.set_items(
            [
                f"Page {result.page_number} ({result.occurrences}) - {result.snippet}"
                for result in results
            ]
        )
        self.show_search_result(0)
        self.controller.update_progress(1.0, f"Found {total_matches} matches")
        if self.pdf_path:
            self.controller.log_service.info(
                f"Search complete: {self.pdf_path.name} query '{query}' "
                f"found {total_matches} matches in {elapsed*1000:.0f}ms"
            )

    def search_failed(self, request_id: int, exc: Exception) -> None:
        if request_id != self.search_request_id:
            return
        message = str(exc) or "Could not search this PDF."
        self.search_results = []
        self.search_results_list.clear()
        self.search_status_label.configure(text="Search failed")
        self.controller.update_progress(0, "Search failed")
        if self.pdf_path:
            self.controller.log_service.error(f"Search failed: {self.pdf_path.name} -- {message}")
        messagebox.showerror("Search failed", message)

    def next_search_result(self) -> None:
        if not self.search_results:
            self.search_document()
            return
        self.show_search_result((self.search_result_index + 1) % len(self.search_results))

    def on_search_result_selected(self) -> None:
        if self.syncing_search_list or not self.search_results:
            return
        index = self.search_results_list.selected_index()
        if index is None:
            return
        self.show_search_result(index)

    def show_search_result(self, index: int) -> None:
        if not self.search_results:
            return
        index = max(0, min(index, len(self.search_results) - 1))
        result = self.search_results[index]
        self.search_result_index = index
        self.search_status_label.configure(
            text=f"{index + 1}/{len(self.search_results)} - page {result.page_number}"
        )
        self.syncing_search_list = True
        self.search_results_list.listbox.selection_clear(0, "end")
        self.search_results_list.listbox.selection_set(index)
        self.search_results_list.listbox.see(index)
        self.syncing_search_list = False

        self.current_page_index = result.page_index
        self.sync_page_controls()
        self.render_current_page()

    def previous_page(self) -> None:
        if not self.preview_info:
            return
        if self.current_page_index > 0:
            self.current_page_index -= 1
            self.sync_page_controls()
            self.render_current_page()

    def next_page(self) -> None:
        if not self.preview_info:
            return
        if self.current_page_index < self.preview_info.page_count - 1:
            self.current_page_index += 1
            self.sync_page_controls()
            self.render_current_page()

    def on_page_selected(self) -> None:
        if self.syncing_page_list or not self.preview_info:
            return
        index = self.page_list.selected_index()
        if index is None or index == self.current_page_index:
            return
        self.current_page_index = index
        self.sync_page_controls()
        self.render_current_page()

    def go_to_page(self) -> None:
        if not self.preview_info:
            return
        try:
            page_number = int(self.page_entry.get().strip())
        except ValueError:
            messagebox.showerror("Invalid page", "Enter a whole page number.")
            return
        if page_number < 1 or page_number > self.preview_info.page_count:
            messagebox.showerror(
                "Invalid page",
                f"Page must be between 1 and {self.preview_info.page_count}.",
            )
            return
        self.current_page_index = page_number - 1
        self.sync_page_controls()
        self.render_current_page()

    def rotate_page(self, amount: int) -> None:
        if not self.preview_info:
            return
        self.rotation_degrees = (self.rotation_degrees + amount) % 360
        self.render_current_page()

    def sync_page_controls(self) -> None:
        page_number = self.current_page_index + 1
        self.page_entry.delete(0, "end")
        self.page_entry.insert(0, str(page_number))
        if self.preview_info:
            self.page_position_label.configure(text=f"/ {self.preview_info.page_count}")
        self.syncing_page_list = True
        self.page_list.listbox.selection_clear(0, "end")
        self.page_list.listbox.selection_set(self.current_page_index)
        self.page_list.listbox.see(self.current_page_index)
        self.syncing_page_list = False

    def resolve_zoom(self, page_index: int) -> float:
        selected_zoom = self.ZOOM_VALUES.get(self.zoom_segment.get())
        if isinstance(selected_zoom, float):
            return selected_zoom
        if not self.session:
            return 1.2

        page_width, page_height = self.session.page_size(page_index)
        if self.rotation_degrees % 180:
            page_width, page_height = page_height, page_width
        visible_width = self.viewer_frame.winfo_width()
        if visible_width < 320:
            visible_width = 840
        visible_height = self.viewer_frame.winfo_height()
        if visible_height < 320:
            visible_height = 610

        target_width = max(260, visible_width - 86)
        target_height = max(260, visible_height - 86)
        width_zoom = target_width / max(1.0, page_width)
        height_zoom = target_height / max(1.0, page_height)
        if selected_zoom == "fit_width":
            return max(0.25, min(3.0, width_zoom))
        return max(0.25, min(3.0, min(width_zoom, height_zoom)))

    def render_current_page(self) -> None:
        if not self.pdf_path or not self.preview_info or not self.session:
            return

        page_index = self.current_page_index
        rotation = self.rotation_degrees % 360
        try:
            zoom = self.resolve_zoom(page_index)
        except Exception as exc:
            self.render_request_id += 1
            self.render_failed(self.render_request_id, exc)
            return

        render_signature = (
            str(self.pdf_path),
            page_index,
            int(round(zoom * 1000)),
            rotation,
        )
        if render_signature == self.active_render_signature:
            return
        if render_signature == self.completed_render_signature and self.page_image is not None:
            self.page_render_label.configure(
                text=f"Page {page_index + 1} ready at {self.zoom_segment.get()}"
            )
            return

        self.render_request_id += 1
        request_id = self.render_request_id
        self.active_render_signature = render_signature
        self.empty_state.grid_remove()
        self.page_shell.grid(row=0, column=0, sticky="n", padx=24, pady=22)

        # Fast path: the image is already cached in the session. Skip the worker
        # entirely so navigation between previously-visited pages is instant.
        session = self.session
        if session.is_cached(page_index, zoom, rotation):
            try:
                image = session.render(page_index, zoom, rotation)
            except Exception as exc:
                self.render_failed(request_id, exc)
                return
            self.render_finished(request_id, image, page_index, zoom)
            self._schedule_prefetch(page_index, zoom, rotation)
            return

        self.image_label.configure(text=f"Rendering page {page_index + 1}...", image=None)
        self.page_render_label.configure(
            text=f"Page {page_index + 1} of {self.preview_info.page_count}"
        )
        self.page_size_label.configure(text="Rendering")
        self.controller.update_progress(0.25, f"Rendering page {page_index + 1}")
        self.render_started_at = time.monotonic()
        self._start_render_progress(request_id, page_index)
        self._start_render_watchdog(request_id, page_index)

        def worker() -> None:
            try:
                image = session.render(page_index, zoom, rotation)
            except Exception as exc:
                self.controller.after(0, lambda exc=exc: self.render_failed(request_id, exc))
                return
            self.controller.after(0, lambda: self.render_finished(request_id, image, page_index, zoom))
            self.controller.after(0, lambda: self._schedule_prefetch(page_index, zoom, rotation))

        run_in_thread(worker)

    # ------------------------------------------------------------------
    # Progress / watchdog
    # ------------------------------------------------------------------

    RENDER_WATCHDOG_SECONDS = 30

    def _start_render_progress(self, request_id: int, page_index: int) -> None:
        """Update the rendering label every 500 ms so the user sees elapsed time."""

        self._cancel_render_progress()

        def tick() -> None:
            if request_id != self.render_request_id or self.active_render_signature is None:
                return
            elapsed = (
                time.monotonic() - self.render_started_at if self.render_started_at else 0
            )
            self.image_label.configure(
                text=f"Rendering page {page_index + 1}...  ({elapsed:.1f}s)"
            )
            self.render_progress_after_id = self.after(500, tick)

        self.render_progress_after_id = self.after(500, tick)

    def _cancel_render_progress(self) -> None:
        if self.render_progress_after_id:
            try:
                self.after_cancel(self.render_progress_after_id)
            except Exception:
                pass
            self.render_progress_after_id = None

    def _start_render_watchdog(self, request_id: int, page_index: int) -> None:
        """Force-fail a render that takes too long so the user is never stuck."""

        self._cancel_render_watchdog()
        timeout_ms = self.RENDER_WATCHDOG_SECONDS * 1000

        def trip() -> None:
            self.render_watchdog_after_id = None
            if request_id != self.render_request_id or self.active_render_signature is None:
                return
            self.render_failed(
                request_id,
                RuntimeError(
                    f"Render of page {page_index + 1} took longer than "
                    f"{self.RENDER_WATCHDOG_SECONDS}s. The PDF may be very complex or corrupted."
                ),
            )

        self.render_watchdog_after_id = self.after(timeout_ms, trip)

    def _cancel_render_watchdog(self) -> None:
        if self.render_watchdog_after_id:
            try:
                self.after_cancel(self.render_watchdog_after_id)
            except Exception:
                pass
            self.render_watchdog_after_id = None

    def _schedule_prefetch(self, page_index: int, zoom: float, rotation: int) -> None:
        """Render the next and previous pages in the background to feel instant."""

        session = self.session
        if session is None or session.closed:
            return
        adjacents = []
        if page_index + 1 < session.page_count:
            adjacents.append(page_index + 1)
        if page_index - 1 >= 0:
            adjacents.append(page_index - 1)
        adjacents = [p for p in adjacents if not session.is_cached(p, zoom, rotation)]
        if not adjacents:
            return

        active_session = session

        def prefetch() -> None:
            for adj in adjacents:
                if active_session.closed or self.session is not active_session:
                    return
                try:
                    active_session.render(adj, zoom, rotation)
                except Exception:
                    return

        run_in_thread(prefetch)

    def render_finished(self, request_id: int, image: Any, page_index: int, zoom: float) -> None:
        if request_id != self.render_request_id:
            return
        self._cancel_render_progress()
        self._cancel_render_watchdog()
        elapsed = (
            time.monotonic() - self.render_started_at if self.render_started_at else 0.0
        )
        self.render_started_at = None
        self.active_render_signature = None
        self.completed_render_signature = (
            str(self.pdf_path),
            page_index,
            int(round(zoom * 1000)),
            self.rotation_degrees % 360,
        )
        self.page_image = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
        self.image_label.configure(image=self.page_image, text="")
        self.sync_page_controls()
        zoom_text = self.zoom_segment.get()
        self.page_render_label.configure(
            text=f"Page {page_index + 1} rendered at {zoom_text}, rotation {self.rotation_degrees} deg ({elapsed:.2f}s)"
        )
        self.page_size_label.configure(text=f"{image.width} x {image.height}px")
        self.scroll_preview_to_top()
        self.controller.update_progress(1.0, f"Previewing page {page_index + 1}")
        if self.pdf_path:
            self.controller.log_service.info(
                f"Preview ready: {self.pdf_path.name} page {page_index + 1} at {zoom:.2f}x "
                f"in {elapsed*1000:.0f}ms"
            )

    def render_failed(self, request_id: int, exc: Exception) -> None:
        if request_id != self.render_request_id:
            return
        self._cancel_render_progress()
        self._cancel_render_watchdog()
        elapsed = (
            time.monotonic() - self.render_started_at if self.render_started_at else 0.0
        )
        self.render_started_at = None
        self.active_render_signature = None
        message = str(exc) or "Could not render PDF page."
        self.image_label.configure(text=message, image=None)
        self.page_size_label.configure(text="Failed")
        self.controller.update_progress(0, "Preview failed")
        if self.pdf_path:
            self.controller.log_service.error(
                f"Preview failed after {elapsed*1000:.0f}ms: {self.pdf_path.name} -- {message}"
            )
        messagebox.showerror("Preview failed", message)

    def scroll_preview_to_top(self) -> None:
        canvas = getattr(self.viewer_frame, "_parent_canvas", None)
        if canvas is not None:
            canvas.yview_moveto(0)

    def cleanup(self) -> None:
        """Release the held PDF document. Called on app close."""

        if self.session is not None:
            try:
                self.session.close()
            except Exception:
                pass
            self.session = None

    def schedule_fit_rerender(self, _event: Any | None = None) -> None:
        if not self.pdf_path or self.zoom_segment.get() not in {"Fit Page", "Fit Width"}:
            return
        size = (self.viewer_frame.winfo_width(), self.viewer_frame.winfo_height())
        if size[0] < 320 or size[1] < 320:
            return
        previous_width, previous_height = self.last_fit_viewport_size
        if abs(size[0] - previous_width) < 24 and abs(size[1] - previous_height) < 24:
            return
        self.last_fit_viewport_size = size
        if self.resize_after_id:
            self.after_cancel(self.resize_after_id)
        self.resize_after_id = self.after(220, self._run_scheduled_rerender)

    def _run_scheduled_rerender(self) -> None:
        self.resize_after_id = None
        self.render_current_page()
