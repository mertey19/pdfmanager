"""Persistent settings stored in data/settings.json."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from app.services.file_service import data_dir


@dataclass
class AppSettings:
    """User-configurable application settings."""

    default_output_folder: str = ""
    theme: str = "dark"
    auto_open_output_folder: bool = False
    safe_filename_mode: bool = True
    remember_recent_files: bool = True
    window_geometry: str = ""


class SettingsService:
    """Load and save application settings."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or data_dir() / "settings.json"

    def load(self) -> AppSettings:
        if not self.path.exists():
            settings = AppSettings()
            self.save(settings)
            return settings
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            payload = {}
        values: dict[str, Any] = asdict(AppSettings())
        values.update({key: payload[key] for key in values.keys() & payload.keys()})
        if values["theme"] not in {"dark", "light"}:
            values["theme"] = "dark"
        return AppSettings(**values)

    def save(self, settings: AppSettings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")

