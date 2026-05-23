"""Recent PDF file storage."""

from __future__ import annotations

import json
from pathlib import Path

from app.services.file_service import data_dir


class RecentFilesService:
    """Maintain a short list of recently opened PDF files."""

    def __init__(self, path: Path | None = None, limit: int = 12) -> None:
        self.path = path or data_dir() / "recent_files.json"
        self.limit = limit

    def load(self) -> list[Path]:
        if not self.path.exists():
            self.save([])
            return []
        try:
            items = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        if not isinstance(items, list):
            return []
        return [Path(item) for item in items if isinstance(item, str)]

    def save(self, paths: list[Path | str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [str(Path(path)) for path in paths[: self.limit]]
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def add(self, path: Path | str) -> None:
        pdf_path = Path(path)
        current = [existing for existing in self.load() if existing != pdf_path]
        self.save([pdf_path, *current])

    def add_many(self, paths: list[Path | str]) -> None:
        current = self.load()
        for path in reversed(paths):
            pdf_path = Path(path)
            current = [existing for existing in current if existing != pdf_path]
            current.insert(0, pdf_path)
        self.save(current)

    def clear(self) -> None:
        self.save([])

