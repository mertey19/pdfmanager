"""PDF merge operation."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from pypdf import PdfWriter

from app.core.pdf_writer_utils import write_pdf_safely
from app.core.result import PDFOperationResult
from app.exceptions.pdf_toolkit_exception import ValidationError
from app.services.file_service import safe_output_path
from app.utils.validators import get_pdf_reader, validate_output_folder, validate_pdf_files

ProgressCallback = Callable[[float, str], None]


def merge_pdfs(
    input_paths: list[Path | str],
    output_folder: Path | str,
    output_name: str = "merged.pdf",
    *,
    progress_callback: ProgressCallback | None = None,
) -> PDFOperationResult:
    """Merge multiple PDF files into a safely named output PDF."""

    pdf_paths = validate_pdf_files(input_paths)
    folder = validate_output_folder(output_folder)
    output_path = safe_output_path(folder, output_name, ".pdf")

    writer = PdfWriter()
    total_files = len(pdf_paths)

    readers: list[tuple[Path, Any]] = []
    expected_pages = 0
    for pdf_path in pdf_paths:
        reader = get_pdf_reader(pdf_path)
        readers.append((pdf_path, reader))
        expected_pages += len(reader.pages)

    total_pages = 0
    for file_index, (pdf_path, reader) in enumerate(readers, start=1):
        for page_index, page in enumerate(reader.pages, start=1):
            writer.add_page(page)
            total_pages += 1
            if progress_callback:
                progress_callback(
                    min(0.95, total_pages / max(1, expected_pages)),
                    f"Adding {pdf_path.name} page {page_index}",
                )
        if progress_callback:
            progress_callback(
                min(0.95, total_pages / max(1, expected_pages)),
                f"Processed {pdf_path.name} ({file_index}/{total_files})",
            )

    if total_pages == 0:
        raise ValidationError("No pages were found in selected PDFs.")

    write_pdf_safely(writer, output_path)
    if progress_callback:
        progress_callback(1.0, f"Created {output_path.name}")

    return PDFOperationResult(
        operation="merge",
        output_paths=[output_path],
        files_processed=total_files,
        pages_processed=total_pages,
        message=f"Merged {total_files} PDFs into {output_path.name}",
    )


def describe_pdf(path: Path | str) -> tuple[Path, int]:
    """Return a validated path and page count for list summaries."""

    pdf_path = Path(path)
    reader = get_pdf_reader(pdf_path)
    return pdf_path, len(reader.pages)
