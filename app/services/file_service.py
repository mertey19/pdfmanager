"""Filesystem helpers for safe application output."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from app.exceptions.pdf_toolkit_exception import ValidationError
from app.utils.safe_filename import ensure_suffix, sanitize_filename
from app.utils.validators import validate_output_folder


def project_root() -> Path:
    """Return the repository/application root."""

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    """Return the app data directory, creating it when needed."""

    path = project_root() / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resolve_default_output_folder(default_folder: str | None = None) -> Path:
    """Resolve a usable default output folder."""

    if default_folder:
        folder = Path(default_folder).expanduser()
        if folder.exists() and folder.is_dir():
            return folder
    downloads = Path.home() / "Downloads"
    return downloads if downloads.exists() else Path.home()


def safe_output_path(output_folder: Path | str, filename: str, suffix: str = ".pdf") -> Path:
    """Return a non-existing output path in a validated folder."""

    folder = validate_output_folder(output_folder)
    safe_name = ensure_suffix(sanitize_filename(filename), suffix)
    candidate = folder / safe_name
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    extension = candidate.suffix
    index = 1
    while True:
        next_candidate = folder / f"{stem} ({index}){extension}"
        if not next_candidate.exists():
            return next_candidate
        index += 1


def safe_output_paths(
    output_folder: Path | str,
    filenames: list[str],
    suffix: str = ".pdf",
) -> list[Path]:
    """Return non-conflicting output paths for a batch of files."""

    folder = validate_output_folder(output_folder)
    reserved: set[str] = set()
    output_paths: list[Path] = []
    for filename in filenames:
        safe_name = ensure_suffix(sanitize_filename(filename), suffix)
        candidate = folder / safe_name
        stem = candidate.stem
        extension = candidate.suffix
        index = 1
        while candidate.exists() or candidate.name.lower() in reserved:
            candidate = folder / f"{stem} ({index}){extension}"
            index += 1
        reserved.add(candidate.name.lower())
        output_paths.append(candidate)
    return output_paths


def copy_to_temporary_source(path: Path) -> Path:
    """Copy a source to a temporary sibling path for operations that require it."""

    temp_path = path.with_suffix(f"{path.suffix}.tmp")
    shutil.copy2(path, temp_path)
    return temp_path


def open_folder(path: Path | str) -> None:
    """Open a folder in the user's file manager."""

    folder = Path(path)
    if not folder.exists():
        raise ValidationError(f"Folder does not exist: {folder}")

    if os.name == "nt":
        os.startfile(str(folder))  # type: ignore[attr-defined]
    elif os.name == "posix":
        opener = "open" if shutil.which("open") else "xdg-open"
        subprocess.Popen([opener, str(folder)])
    else:
        raise ValidationError("Opening folders is not supported on this platform.")
