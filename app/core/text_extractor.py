"""Text extraction from PDF pages."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from app.core.page_range_parser import parse_page_ranges
from app.core.result import PDFOperationResult
from app.exceptions.pdf_toolkit_exception import ValidationError
from app.services.file_service import safe_output_path
from app.utils.validators import get_pdf_reader, validate_output_folder, validate_pdf_path

ProgressCallback = Callable[[float, str], None]


def extract_text(
    input_path: Path | str,
    output_folder: Path | str,
    output_name: str = "extracted_text.txt",
    *,
    page_ranges: str | None = None,
    include_page_numbers: bool = True,
    progress_callback: ProgressCallback | None = None,
) -> tuple[PDFOperationResult, str]:
    """Extract text to a .txt file and return a preview string."""

    pdf_path = validate_pdf_path(input_path)
    folder = validate_output_folder(output_folder)
    reader = get_pdf_reader(pdf_path)
    total_pages = len(reader.pages)
    page_indexes = (
        parse_page_ranges(page_ranges, total_pages, zero_based=True)
        if page_ranges and page_ranges.strip()
        else list(range(total_pages))
    )
    output_path = safe_output_path(folder, output_name, ".txt")

    chunks: list[str] = []
    for position, page_index in enumerate(page_indexes, start=1):
        page_number = page_index + 1
        raw_text = reader.pages[page_index].extract_text()
        text = raw_text.strip() if raw_text else "[No extractable text on this page]"
        if include_page_numbers:
            chunks.append(f"--- Page {page_number} ---\n{text}")
        else:
            chunks.append(text)
        if progress_callback:
            progress_callback(position / len(page_indexes) * 0.95, f"Extracted page {page_number}")

    content = "\n\n".join(chunks).strip() + "\n"
    if output_path.exists():
        raise ValidationError(f"Output already exists: {output_path}")
    try:
        output_path.write_text(content, encoding="utf-8")
    except Exception:
        output_path.unlink(missing_ok=True)
        raise

    if progress_callback:
        progress_callback(1.0, f"Created {output_path.name}")

    result = PDFOperationResult(
        operation="extract_text",
        output_paths=[output_path],
        files_processed=1,
        pages_processed=len(page_indexes),
        message=f"Extracted text from {len(page_indexes)} pages of {pdf_path.name}",
    )
    return result, content[:6000]
