"""Validation helpers for user input and PDF files."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.exceptions.pdf_toolkit_exception import (
    EncryptedPDFError,
    PDFOperationError,
    ValidationError,
)


def require_files(paths: list[Path | str], label: str = "PDF file") -> list[Path]:
    """Validate that a non-empty list of paths exists."""

    if not paths:
        raise ValidationError(f"Select at least one {label}.")
    return [Path(path).expanduser() for path in paths]


def validate_pdf_path(path: Path | str) -> Path:
    """Validate basic filesystem properties for a PDF path."""

    pdf_path = Path(path).expanduser()
    if not pdf_path.exists():
        raise ValidationError(f"File not found: {pdf_path}")
    if not pdf_path.is_file():
        raise ValidationError(f"Not a file: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValidationError(f"Not a PDF file: {pdf_path.name}")
    if pdf_path.stat().st_size <= 0:
        raise ValidationError(f"PDF file is empty: {pdf_path.name}")
    return pdf_path


def validate_pdf_files(paths: list[Path | str]) -> list[Path]:
    """Validate multiple PDF paths."""

    return [validate_pdf_path(path) for path in require_files(paths)]


def validate_output_folder(path: Path | str) -> Path:
    """Validate that an output folder exists and can be written to."""

    folder = Path(path).expanduser()
    if not folder.exists():
        raise ValidationError(f"Output folder does not exist: {folder}")
    if not folder.is_dir():
        raise ValidationError(f"Output location is not a folder: {folder}")
    probe = folder / ".pdf_toolkit_write_test"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except PermissionError as exc:
        raise ValidationError(f"No permission to write to output folder: {folder}") from exc
    except OSError as exc:
        raise ValidationError(f"Output folder is not writable: {folder}") from exc
    return folder


def get_pdf_reader(path: Path | str) -> PdfReader:
    """Return a pypdf reader after validating and rejecting encrypted PDFs."""

    pdf_path = validate_pdf_path(path)
    try:
        reader = PdfReader(str(pdf_path))
    except PdfReadError as exc:
        raise PDFOperationError(f"Invalid or corrupted PDF: {pdf_path.name}") from exc
    except PermissionError as exc:
        raise ValidationError(f"Permission denied reading PDF: {pdf_path}") from exc
    except OSError as exc:
        raise PDFOperationError(f"Could not read PDF: {pdf_path.name}") from exc

    if reader.is_encrypted:
        raise EncryptedPDFError(
            f"'{pdf_path.name}' is encrypted or password-protected and cannot be processed."
        )
    return reader


def get_pdf_page_count(path: Path | str) -> int:
    """Return the number of pages in a PDF."""

    reader = get_pdf_reader(path)
    return len(reader.pages)

