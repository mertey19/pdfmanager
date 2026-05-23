"""Tests for safe output names."""

from __future__ import annotations

from pathlib import Path

from app.services.file_service import safe_output_path, safe_output_paths
from app.utils.safe_filename import ensure_suffix, sanitize_filename


def test_sanitize_filename_removes_invalid_characters() -> None:
    assert sanitize_filename('bad<>:"/\\|?* name.pdf') == "bad_ name.pdf"


def test_sanitize_filename_handles_reserved_windows_names() -> None:
    assert sanitize_filename("CON.pdf") == "CON_file.pdf"


def test_ensure_suffix_adds_missing_extension() -> None:
    assert ensure_suffix("merged", ".pdf") == "merged.pdf"
    assert ensure_suffix("notes.txt", ".txt") == "notes.txt"


def test_safe_output_path_auto_renames_existing_file(tmp_path: Path) -> None:
    (tmp_path / "merged.pdf").write_text("existing", encoding="utf-8")
    assert safe_output_path(tmp_path, "merged.pdf") == tmp_path / "merged (1).pdf"


def test_safe_output_paths_reserves_batch_names(tmp_path: Path) -> None:
    paths = safe_output_paths(tmp_path, ["page.pdf", "page.pdf", "page (1).pdf"])
    assert paths == [
        tmp_path / "page.pdf",
        tmp_path / "page (1).pdf",
        tmp_path / "page (1) (1).pdf",
    ]

