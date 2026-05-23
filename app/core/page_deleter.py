"""Create a new PDF with selected pages removed."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from pypdf import PdfWriter

from app.core.page_range_parser import parse_page_ranges
from app.core.pdf_writer_utils import write_pdf_safely
from app.core.result import PDFOperationResult
from app.exceptions.pdf_toolkit_exception import ValidationError
from app.services.file_service import safe_output_path
from app.utils.validators import get_pdf_reader, validate_output_folder, validate_pdf_path

ProgressCallback = Callable[[float, str], None]


def delete_pages(
    input_path: Path | str,
    pages_to_remove: str,
    output_folder: Path | str,
    output_name: str = "pages_deleted.pdf",
    *,
    progress_callback: ProgressCallback | None = None,
) -> PDFOperationResult:
    """Save a copy of the PDF without the selected pages."""

    pdf_path = validate_pdf_path(input_path)
    folder = validate_output_folder(output_folder)
    reader = get_pdf_reader(pdf_path)
    total_pages = len(reader.pages)
    remove_indexes = set(parse_page_ranges(pages_to_remove, total_pages, zero_based=True))
    if len(remove_indexes) == total_pages:
        raise ValidationError("At least one page must remain after deletion.")

    output_path = safe_output_path(folder, output_name, ".pdf")
    writer = PdfWriter()
    kept_pages = 0
    for page_index, page in enumerate(reader.pages):
        if page_index in remove_indexes:
            continue
        writer.add_page(page)
        kept_pages += 1
        if progress_callback:
            progress_callback(kept_pages / (total_pages - len(remove_indexes)) * 0.95, f"Keeping page {page_index + 1}")

    write_pdf_safely(writer, output_path)
    if progress_callback:
        progress_callback(1.0, f"Created {output_path.name}")

    return PDFOperationResult(
        operation="delete_pages",
        output_paths=[output_path],
        files_processed=1,
        pages_processed=kept_pages,
        message=f"Removed {len(remove_indexes)} pages from a copy of {pdf_path.name}",
    )

