"""Logging setup and in-app activity log fanout."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from app.services.file_service import data_dir


class ActivityLogService:
    """Application logger that also notifies GUI subscribers."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.log_path = log_path or data_dir() / "app.log"
        self.subscribers: list[Callable[[str, str], None]] = []
        self.logger = logging.getLogger("pdf_toolkit_pro")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        if not self.logger.handlers:
            self._add_file_handler()

    def _add_file_handler(self) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(self.log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        self.logger.addHandler(handler)

    def subscribe(self, callback: Callable[[str, str], None]) -> None:
        self.subscribers.append(callback)

    def _emit(self, level: str, message: str) -> None:
        getattr(self.logger, level.lower())(message)
        for callback in self.subscribers:
            callback(level.upper(), message)

    def info(self, message: str) -> None:
        self._emit("info", message)

    def error(self, message: str) -> None:
        self._emit("error", message)

    def warning(self, message: str) -> None:
        self._emit("warning", message)

    def recent_lines(self, limit: int = 80) -> list[str]:
        """Return recent log file lines for the in-app panel."""

        if not self.log_path.exists():
            return []
        try:
            return self.log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]
        except OSError:
            return []

    def clear_file(self) -> None:
        """Clear the log file safely even when the file handler is active."""

        for handler in list(self.logger.handlers):
            handler.flush()
            handler.close()
            self.logger.removeHandler(handler)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.write_text("", encoding="utf-8")
        self._add_file_handler()
