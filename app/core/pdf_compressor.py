"""Best-effort PDF compression using pypdf."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from pypdf import PdfWriter

from app.core.pdf_writer_utils import write_pdf_safely
from app.core.result import PDFOperationResult
from app.services.file_service import safe_output_path
from app.utils.formatters import format_bytes
from app.utils.validators import get_pdf_reader, validate_output_folder, validate_pdf_path

ProgressCallback = Callable[[float, str], None]


def compress_pdf(
    input_path: Path | str,
    output_folder: Path | str,
    output_name: str = "compressed.pdf",
    *,
    progress_callback: ProgressCallback | None = None,
) -> PDFOperationResult:
    """Compress page content streams where pypdf supports it.

    This is intentionally labeled best-effort because image-heavy scanned PDFs
    often require external optimizers for meaningful size reduction.
    """

    pdf_path = validate_pdf_path(input_path)
    folder = validate_output_folder(output_folder)
    reader = get_pdf_reader(pdf_path)
    output_path = safe_output_path(folder, output_name, ".pdf")
    writer = PdfWriter()

    total_pages = len(reader.pages)
    for position, page in enumerate(reader.pages, start=1):
        try:
            page.compress_content_streams()
        except Exception:
            pass
        writer.add_page(page)
        if progress_callback:
            progress_callback(position / max(1, total_pages) * 0.95, f"Compressing page {position}")

    if reader.metadata:
        writer.add_metadata(dict(reader.metadata))

    write_pdf_safely(writer, output_path)
    before = pdf_path.stat().st_size
    after = output_path.stat().st_size
    if progress_callback:
        progress_callback(1.0, f"Created {output_path.name}")

    delta = before - after
    message = (
        f"Compressed {pdf_path.name}: {format_bytes(before)} to {format_bytes(after)}"
        if delta > 0
        else f"Created optimized copy. Size changed from {format_bytes(before)} to {format_bytes(after)}"
    )
    return PDFOperationResult(
        operation="compress",
        output_paths=[output_path],
        files_processed=1,
        pages_processed=total_pages,
        message=message,
    )

