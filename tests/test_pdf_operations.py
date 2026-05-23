"""Integration-style tests for PDF operations using temporary files."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.page_deleter import delete_pages
from app.core.page_extractor import extract_pages
from app.core.pdf_compressor import compress_pdf
from app.core.pdf_merger import merge_pdfs
from app.core.pdf_splitter import SPLIT_EVERY_N_PAGES, preview_split_outputs, split_pdf
from app.core.text_extractor import extract_text
from app.exceptions.pdf_toolkit_exception import ValidationError

from conftest import count_pages, create_blank_pdf


def test_merge_operation_creates_safe_output_and_preserves_sources(tmp_path: Path) -> None:
    first = create_blank_pdf(tmp_path / "first.pdf", pages=2)
    second = create_blank_pdf(tmp_path / "second.pdf", pages=1)
    (tmp_path / "merged.pdf").write_text("existing", encoding="utf-8")

    result = merge_pdfs([first, second], tmp_path, "merged.pdf")

    assert result.output_paths == [tmp_path / "merged (1).pdf"]
    assert count_pages(result.output_paths[0]) == 3
    assert count_pages(first) == 2
    assert count_pages(second) == 1


def test_extract_pages_operation_keeps_requested_order(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "source.pdf", pages=4)

    result = extract_pages(source, "3, 1", tmp_path, "extract.pdf")

    assert result.pages_processed == 2
    assert count_pages(result.output_paths[0]) == 2
    assert count_pages(source) == 4


def test_delete_pages_operation_never_modifies_original(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "source.pdf", pages=4)

    result = delete_pages(source, "2-3", tmp_path, "remaining.pdf")

    assert result.pages_processed == 2
    assert count_pages(result.output_paths[0]) == 2
    assert count_pages(source) == 4


def test_delete_pages_rejects_deleting_every_page(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "source.pdf", pages=2)

    with pytest.raises(ValidationError):
        delete_pages(source, "1-2", tmp_path, "empty.pdf")


def test_split_pdf_every_n_pages_and_preview(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "source.pdf", pages=5)

    preview = preview_split_outputs(
        source,
        tmp_path,
        mode=SPLIT_EVERY_N_PAGES,
        every_n_pages=2,
    )
    result = split_pdf(source, tmp_path, mode=SPLIT_EVERY_N_PAGES, every_n_pages=2)

    assert preview == [
        tmp_path / "source_pages_1-2.pdf",
        tmp_path / "source_pages_3-4.pdf",
        tmp_path / "source_page_05.pdf",
    ]
    assert [count_pages(path) for path in result.output_paths] == [2, 2, 1]


def test_extract_text_falls_back_for_blank_pages(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "blank.pdf", pages=2)

    result, preview = extract_text(source, tmp_path, "text.txt", page_ranges="2")

    assert result.output_paths == [tmp_path / "text.txt"]
    assert "[No extractable text on this page]" in preview
    assert (tmp_path / "text.txt").read_text(encoding="utf-8").startswith("--- Page 2 ---")


def test_compress_pdf_creates_copy(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "source.pdf", pages=1)

    result = compress_pdf(source, tmp_path, "compressed.pdf")

    assert result.output_paths == [tmp_path / "compressed.pdf"]
    assert count_pages(result.output_paths[0]) == 1
    assert count_pages(source) == 1
