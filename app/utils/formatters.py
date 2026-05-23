"""Formatting helpers for display text."""

from __future__ import annotations

from pathlib import Path


def format_bytes(size: int) -> str:
    """Return a human-readable file size."""

    units = ("B", "KB", "MB", "GB", "TB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def display_path(path: Path | str, max_length: int = 72) -> str:
    """Compact a long path for UI labels while preserving the file name."""

    path_text = str(path)
    if len(path_text) <= max_length:
        return path_text
    file_name = Path(path_text).name
    remaining = max(8, max_length - len(file_name) - 5)
    return f"{path_text[:remaining]}...{file_name}"


def pluralize(count: int, singular: str, plural: str | None = None) -> str:
    """Return a count with the correct noun."""

    word = singular if count == 1 else plural or f"{singular}s"
    return f"{count} {word}"

