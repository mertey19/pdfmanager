"""Tests for validation helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.exceptions.pdf_toolkit_exception import PDFOperationError, ValidationError
from app.utils.validators import get_pdf_page_count, get_pdf_reader, validate_pdf_path

from conftest import create_blank_pdf


def test_validate_pdf_path_accepts_real_pdf(tmp_path: Path) -> None:
    pdf_path = create_blank_pdf(tmp_path / "sample.pdf")
    assert validate_pdf_path(pdf_path) == pdf_path


def test_validate_pdf_path_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        validate_pdf_path(tmp_path / "missing.pdf")


def test_validate_pdf_path_rejects_non_pdf_extension(tmp_path: Path) -> None:
    text_path = tmp_path / "not_pdf.txt"
    text_path.write_text("hello", encoding="utf-8")
    with pytest.raises(ValidationError):
        validate_pdf_path(text_path)


def test_get_pdf_reader_rejects_corrupted_pdf(tmp_path: Path) -> None:
    bad_pdf = tmp_path / "broken.pdf"
    bad_pdf.write_text("not a real pdf", encoding="utf-8")
    with pytest.raises(PDFOperationError):
        get_pdf_reader(bad_pdf)


def test_get_pdf_page_count(tmp_path: Path) -> None:
    pdf_path = create_blank_pdf(tmp_path / "three.pdf", pages=3)
    assert get_pdf_page_count(pdf_path) == 3
