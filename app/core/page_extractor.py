"""Extract selected pages into a new PDF."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from pypdf import PdfWriter

from app.core.page_range_parser import parse_page_ranges
from app.core.pdf_writer_utils import write_pdf_safely
from app.core.result import PDFOperationResult
from app.services.file_service import safe_output_path
from app.utils.validators import get_pdf_reader, validate_output_folder, validate_pdf_path

ProgressCallback = Callable[[float, str], None]


def extract_pages(
    input_path: Path | str,
    page_ranges: str,
    output_folder: Path | str,
    output_name: str = "extracted_pages.pdf",
    *,
    progress_callback: ProgressCallback | None = None,
) -> PDFOperationResult:
    """Save selected pages from a PDF into a new safely named PDF."""

    pdf_path = validate_pdf_path(input_path)
    folder = validate_output_folder(output_folder)
    reader = get_pdf_reader(pdf_path)
    page_indexes = parse_page_ranges(page_ranges, len(reader.pages), zero_based=True)
    output_path = safe_output_path(folder, output_name, ".pdf")

    writer = PdfWriter()
    for position, page_index in enumerate(page_indexes, start=1):
        writer.add_page(reader.pages[page_index])
        if progress_callback:
            progress_callback(position / len(page_indexes) * 0.95, f"Extracting page {page_index + 1}")

    write_pdf_safely(writer, output_path)
    if progress_callback:
        progress_callback(1.0, f"Created {output_path.name}")

    return PDFOperationResult(
        operation="extract_pages",
        output_paths=[output_path],
        files_processed=1,
        pages_processed=len(page_indexes),
        message=f"Extracted {len(page_indexes)} pages from {pdf_path.name}",
    )

