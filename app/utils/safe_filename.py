"""Safe output filename helpers.

These helpers make every write target explicit and collision-resistant. The app
never overwrites an existing user file unless future code opts into that
behavior intentionally.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.exceptions.pdf_toolkit_exception import ValidationError

WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

INVALID_FILENAME_CHARS = r'<>:"/\|?*'


def sanitize_filename(name: str, default: str = "output") -> str:
    """Return a filesystem-friendly filename while preserving the extension."""

    cleaned = "".join("_" if char in INVALID_FILENAME_CHARS else char for char in name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".")
    cleaned = re.sub(r"_+", "_", cleaned)
    if not cleaned:
        cleaned = default

    path = Path(cleaned)
    stem = path.stem.strip().strip(".") or default
    suffix = path.suffix.strip()
    if stem.upper() in WINDOWS_RESERVED_NAMES:
        stem = f"{stem}_file"
    return f"{stem}{suffix}"


def ensure_suffix(filename: str, suffix: str) -> str:
    """Ensure a filename has the requested suffix."""

    if not suffix.startswith("."):
        suffix = f".{suffix}"
    path = Path(filename)
    if path.suffix.lower() != suffix.lower():
        return f"{filename}{suffix}"
    return filename


def safe_output_path(output_folder: Path | str, filename: str, suffix: str = ".pdf") -> Path:
    """Return a safe output path, auto-renaming if the target already exists."""

    folder = Path(output_folder).expanduser()
    if not folder.exists():
        raise ValidationError(f"Output folder does not exist: {folder}")
    if not folder.is_dir():
        raise ValidationError(f"Output location is not a folder: {folder}")

    safe_name = ensure_suffix(sanitize_filename(filename), suffix)
    candidate = folder / safe_name
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix_text = candidate.suffix
    counter = 1
    while True:
        renamed = folder / f"{stem} ({counter}){suffix_text}"
        if not renamed.exists():
            return renamed
        counter += 1

