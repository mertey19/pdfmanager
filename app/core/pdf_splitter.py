"""PDF split operation."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from pypdf import PdfWriter

from app.core.page_range_parser import parse_page_range_groups
from app.core.pdf_writer_utils import write_pdf_safely
from app.core.result import PDFOperationResult
from app.exceptions.pdf_toolkit_exception import ValidationError
from app.services.file_service import safe_output_paths
from app.utils.safe_filename import sanitize_filename
from app.utils.validators import get_pdf_reader, validate_output_folder, validate_pdf_path

ProgressCallback = Callable[[float, str], None]

SPLIT_EVERY_PAGE = "every_page"
SPLIT_CUSTOM_RANGES = "custom_ranges"
SPLIT_EVERY_N_PAGES = "every_n_pages"


def preview_split_outputs(
    input_path: Path | str,
    output_folder: Path | str,
    *,
    mode: str,
    ranges_text: str = "",
    every_n_pages: int | None = None,
) -> list[Path]:
    """Return the safe output paths that a split operation would create."""

    pdf_path = validate_pdf_path(input_path)
    folder = validate_output_folder(output_folder)
    reader = get_pdf_reader(pdf_path)
    page_count = len(reader.pages)
    groups = _build_split_groups(page_count, mode=mode, ranges_text=ranges_text, every_n_pages=every_n_pages)
    filenames = _split_filenames(pdf_path.stem, groups, page_count)
    return safe_output_paths(folder, filenames, ".pdf")


def split_pdf(
    input_path: Path | str,
    output_folder: Path | str,
    *,
    mode: str,
    ranges_text: str = "",
    every_n_pages: int | None = None,
    progress_callback: ProgressCallback | None = None,
) -> PDFOperationResult:
    """Split a PDF by page, custom ranges, or fixed-size chunks."""

    pdf_path = validate_pdf_path(input_path)
    folder = validate_output_folder(output_folder)
    reader = get_pdf_reader(pdf_path)
    page_count = len(reader.pages)
    groups = _build_split_groups(page_count, mode=mode, ranges_text=ranges_text, every_n_pages=every_n_pages)
    output_paths = safe_output_paths(folder, _split_filenames(pdf_path.stem, groups, page_count), ".pdf")

    total_pages = sum(len(indexes) for _, indexes in groups)
    pages_done = 0
    created_paths: list[Path] = []

    try:
        for output_path, (label, indexes) in zip(output_paths, groups, strict=True):
            writer = PdfWriter()
            for index in indexes:
                writer.add_page(reader.pages[index])
                pages_done += 1
                if progress_callback:
                    progress_callback(
                        pages_done / max(1, total_pages),
                        f"Writing pages {label}",
                    )
            created_paths.append(write_pdf_safely(writer, output_path))
    except Exception:
        for created_path in created_paths:
            created_path.unlink(missing_ok=True)
        raise

    if progress_callback:
        progress_callback(1.0, f"Created {len(created_paths)} split PDFs")

    return PDFOperationResult(
        operation="split",
        output_paths=created_paths,
        files_processed=1,
        pages_processed=total_pages,
        message=f"Split {pdf_path.name} into {len(created_paths)} PDFs",
    )


def _build_split_groups(
    page_count: int,
    *,
    mode: str,
    ranges_text: str,
    every_n_pages: int | None,
) -> list[tuple[str, list[int]]]:
    if mode == SPLIT_EVERY_PAGE:
        return [(str(page_number), [page_number - 1]) for page_number in range(1, page_count + 1)]

    if mode == SPLIT_CUSTOM_RANGES:
        return parse_page_range_groups(ranges_text, page_count, zero_based=True)

    if mode == SPLIT_EVERY_N_PAGES:
        if every_n_pages is None or every_n_pages < 1:
            raise ValidationError("Enter a split size of 1 page or more.")
        groups: list[tuple[str, list[int]]] = []
        for start_index in range(0, page_count, every_n_pages):
            end_index = min(start_index + every_n_pages, page_count)
            label = f"{start_index + 1}-{end_index}"
            groups.append((label, list(range(start_index, end_index))))
        return groups

    raise ValidationError(f"Unsupported split mode: {mode}")


def _split_filenames(
    input_stem: str,
    groups: list[tuple[str, list[int]]],
    page_count: int,
) -> list[str]:
    width = max(2, len(str(page_count)))
    clean_stem = sanitize_filename(input_stem or "split")
    filenames: list[str] = []
    for label, indexes in groups:
        if len(indexes) == 1:
            page_number = indexes[0] + 1
            filenames.append(f"{clean_stem}_page_{page_number:0{width}d}.pdf")
        else:
            filenames.append(f"{clean_stem}_pages_{label}.pdf")
    return filenames

