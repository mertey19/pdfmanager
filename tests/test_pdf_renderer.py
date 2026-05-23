"""Tests for PDF preview rendering."""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from app.core.pdf_renderer import (
    PDFSession,
    get_pdf_page_size,
    load_pdf_preview_info,
    render_pdf_page,
)
from app.exceptions.pdf_toolkit_exception import PDFOperationError, ValidationError

from conftest import create_blank_pdf


def create_text_pdf(path: Path, pages: list[str]) -> Path:
    document = fitz.open()
    for text in pages:
        page = document.new_page(width=240, height=180)
        page.insert_text((24, 52), text, fontsize=11)
    document.save(str(path))
    document.close()
    return path


def test_load_pdf_preview_info(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "preview.pdf", pages=2)

    info = load_pdf_preview_info(source)

    assert info.path == source
    assert info.page_count == 2
    assert info.is_encrypted is False


def test_render_pdf_page_returns_image(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "preview.pdf", pages=1)

    image = render_pdf_page(source, 0, zoom=1.0)

    assert image.width > 0
    assert image.height > 0
    assert image.mode == "RGB"


def test_get_pdf_page_size(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "preview.pdf", pages=1)

    width, height = get_pdf_page_size(source, 0)

    assert width == 72
    assert height == 72


def test_session_renders_and_caches(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "session.pdf", pages=3)
    with PDFSession(source) as session:
        assert session.page_count == 3
        assert session.is_cached(0, 1.0, 0) is False
        first = session.render(0, 1.0)
        assert first.width > 0 and first.height > 0
        assert session.is_cached(0, 1.0, 0) is True
        second = session.render(0, 1.0)
        assert second is first  # same cached object


def test_session_page_size_is_cached(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "session.pdf", pages=2)
    with PDFSession(source) as session:
        first = session.page_size(1)
        second = session.page_size(1)
        assert first == second == (72.0, 72.0)


def test_session_rejects_out_of_range(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "session.pdf", pages=1)
    with PDFSession(source) as session:
        with pytest.raises(ValidationError):
            session.render(5, 1.0)
        with pytest.raises(ValidationError):
            session.page_size(-1)


def test_session_rejects_render_after_close(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "session.pdf", pages=1)
    session = PDFSession(source)
    session.close()
    assert session.closed is True
    with pytest.raises(PDFOperationError):
        session.render(0, 1.0)
    # close() is idempotent
    session.close()


def test_session_lru_evicts_oldest(tmp_path: Path) -> None:
    source = create_blank_pdf(tmp_path / "session.pdf", pages=4)
    with PDFSession(source, max_cache=2) as session:
        session.render(0, 1.0)
        session.render(1, 1.0)
        session.render(2, 1.0)
        # Page 0 should have been evicted; page 2 is the newest
        assert session.is_cached(0, 1.0, 0) is False
        assert session.is_cached(1, 1.0, 0) is True
        assert session.is_cached(2, 1.0, 0) is True


def test_session_close_does_not_block(tmp_path: Path) -> None:
    """close() must return quickly even with renders in flight."""

    import threading
    import time

    source = create_blank_pdf(tmp_path / "concurrent.pdf", pages=8)
    session = PDFSession(source)

    barrier = threading.Event()

    def render_in_background() -> None:
        for i in range(8):
            try:
                session.render(i, 1.0)
            except Exception:
                pass
        barrier.set()

    worker = threading.Thread(target=render_in_background, daemon=True)
    worker.start()
    # Give worker a moment to begin
    time.sleep(0.02)
    started_close = time.monotonic()
    session.close()
    close_duration = time.monotonic() - started_close
    # Close should be near-instant regardless of pending renders.
    assert close_duration < 0.5, f"close() took {close_duration:.3f}s"
    # Outstanding renders should finish on their own without blocking
    barrier.wait(timeout=10)
    assert session.closed is True


def test_session_concurrent_renders(tmp_path: Path) -> None:
    """Multiple threads can render different pages concurrently without contention."""

    import threading

    source = create_blank_pdf(tmp_path / "parallel.pdf", pages=4)
    with PDFSession(source) as session:
        results: dict[int, bool] = {}

        def worker(index: int) -> None:
            img = session.render(index, 1.0)
            results[index] = img.width > 0 and img.height > 0

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5)
        assert results == {0: True, 1: True, 2: True, 3: True}


def test_session_search_text_returns_matching_pages(tmp_path: Path) -> None:
    source = create_text_pdf(
        tmp_path / "searchable.pdf",
        [
            "Alpha beta contract terms.",
            "This page has no relevant word.",
            "Final beta section with another beta mention.",
        ],
    )

    with PDFSession(source) as session:
        results = session.search_text("beta")

    assert [result.page_number for result in results] == [1, 3]
    assert [result.occurrences for result in results] == [1, 2]
    assert "beta" in results[0].snippet.casefold()


def test_session_search_text_is_case_insensitive(tmp_path: Path) -> None:
    source = create_text_pdf(tmp_path / "searchable.pdf", ["Invoice TOTAL due."])

    with PDFSession(source) as session:
        results = session.search_text("total")

    assert len(results) == 1
    assert results[0].page_number == 1


def test_session_search_text_rejects_empty_query(tmp_path: Path) -> None:
    source = create_text_pdf(tmp_path / "searchable.pdf", ["A little text."])

    with PDFSession(source) as session:
        with pytest.raises(ValidationError):
            session.search_text("   ")
