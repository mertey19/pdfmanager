"""Internal helpers for writing PDFs without risking user files."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfWriter

from app.exceptions.pdf_toolkit_exception import PDFOperationError, ValidationError


def write_pdf_safely(writer: PdfWriter, output_path: Path) -> Path:
    """Write a PDF through a temporary file and never overwrite the target."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        raise ValidationError(f"Output already exists: {output_path}")

    temp_path = _temporary_pdf_path(output_path)
    try:
        with temp_path.open("wb") as output_file:
            writer.write(output_file)
        if output_path.exists():
            raise ValidationError(f"Output already exists: {output_path}")
        temp_path.rename(output_path)
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        if isinstance(exc, ValidationError):
            raise
        raise PDFOperationError(f"Failed writing output PDF: {output_path.name}") from exc
    return output_path


def _temporary_pdf_path(output_path: Path) -> Path:
    index = 0
    while True:
        suffix = ".tmp" if index == 0 else f".tmp{index}"
        candidate = output_path.with_name(f".{output_path.stem}{suffix}{output_path.suffix}")
        if not candidate.exists():
            return candidate
        index += 1

