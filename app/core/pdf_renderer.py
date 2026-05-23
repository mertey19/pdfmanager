"""PDF page rendering for the in-app viewer."""

from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import fitz
from PIL import Image

from app.exceptions.pdf_toolkit_exception import EncryptedPDFError, PDFOperationError, ValidationError
from app.utils.validators import validate_pdf_path


@dataclass(frozen=True)
class PDFPreviewInfo:
    """Basic information needed by the viewer."""

    path: Path
    page_count: int
    title: str
    is_encrypted: bool


@dataclass(frozen=True)
class PDFSearchResult:
    """One page-level text search hit inside a PDF session."""

    page_index: int
    page_number: int
    occurrences: int
    snippet: str


def load_pdf_preview_info(path: Path | str) -> PDFPreviewInfo:
    """Open a PDF and return viewer metadata."""

    pdf_path = validate_pdf_path(path)
    try:
        with fitz.open(str(pdf_path)) as document:
            encrypted = bool(document.needs_pass)
            if encrypted:
                raise EncryptedPDFError(
                    f"'{pdf_path.name}' is encrypted or password-protected and cannot be previewed."
                )
            title = (document.metadata or {}).get("title") or pdf_path.stem
            return PDFPreviewInfo(
                path=pdf_path,
                page_count=document.page_count,
                title=title,
                is_encrypted=encrypted,
            )
    except EncryptedPDFError:
        raise
    except Exception as exc:
        raise PDFOperationError(f"Could not open PDF preview: {pdf_path.name}") from exc


def get_pdf_page_size(path: Path | str, page_index: int) -> tuple[float, float]:
    """Return a page size in PDF points."""

    pdf_path = validate_pdf_path(path)
    stamp = _file_stamp(pdf_path)
    return _get_pdf_page_size_cached(str(pdf_path.resolve()), stamp[0], stamp[1], page_index)


@lru_cache(maxsize=512)
def _get_pdf_page_size_cached(
    pdf_path_text: str,
    mtime_ns: int,
    file_size: int,
    page_index: int,
) -> tuple[float, float]:
    pdf_path = Path(pdf_path_text)
    try:
        with fitz.open(str(pdf_path)) as document:
            if document.needs_pass:
                raise EncryptedPDFError(
                    f"'{pdf_path.name}' is encrypted or password-protected and cannot be previewed."
                )
            if page_index < 0 or page_index >= document.page_count:
                raise ValidationError(
                    f"Page {page_index + 1} is outside this PDF. Total pages: {document.page_count}."
                )
            rect = document.load_page(page_index).rect
            return float(rect.width), float(rect.height)
    except (EncryptedPDFError, ValidationError):
        raise
    except Exception as exc:
        raise PDFOperationError(f"Could not inspect page {page_index + 1} of {pdf_path.name}") from exc


def render_pdf_page(
    path: Path | str,
    page_index: int,
    zoom: float = 1.25,
    *,
    rotation: int = 0,
) -> Image.Image:
    """Render one PDF page to a PIL image."""

    pdf_path = validate_pdf_path(path)
    if zoom <= 0:
        raise ValidationError("Zoom must be greater than zero.")

    stamp = _file_stamp(pdf_path)
    zoom_key = int(round(zoom * 1000))
    image = _render_pdf_page_cached(
        str(pdf_path.resolve()),
        stamp[0],
        stamp[1],
        page_index,
        zoom_key,
        rotation % 360,
    )
    return image.copy()


@lru_cache(maxsize=32)
def _render_pdf_page_cached(
    pdf_path_text: str,
    mtime_ns: int,
    file_size: int,
    page_index: int,
    zoom_key: int,
    rotation: int,
) -> Image.Image:
    pdf_path = Path(pdf_path_text)
    zoom = zoom_key / 1000
    try:
        with fitz.open(str(pdf_path)) as document:
            if document.needs_pass:
                raise EncryptedPDFError(
                    f"'{pdf_path.name}' is encrypted or password-protected and cannot be previewed."
                )
            if page_index < 0 or page_index >= document.page_count:
                raise ValidationError(
                    f"Page {page_index + 1} is outside this PDF. Total pages: {document.page_count}."
                )
            page = document.load_page(page_index)
            matrix = fitz.Matrix(zoom, zoom).prerotate(rotation % 360)
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    except (EncryptedPDFError, ValidationError):
        raise
    except Exception as exc:
        raise PDFOperationError(f"Could not render page {page_index + 1} of {pdf_path.name}") from exc


def clear_pdf_render_cache() -> None:
    """Clear cached page sizes and rendered preview images."""

    _get_pdf_page_size_cached.cache_clear()
    _render_pdf_page_cached.cache_clear()


def _file_stamp(path: Path) -> tuple[int, int]:
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_size


class PDFSession:
    """Image cache + page-size cache for the in-app viewer.

    fitz Document objects are NOT thread-safe so we used to serialise every
    render through a single re-entrant lock. The lock made prefetch and the
    user-requested render contend for the same resource, which froze the UI
    whenever a heavy page was being rendered.

    This rewrite keeps the cache (shared, with a small lock that's only held
    for dict updates) but opens a fresh ``fitz.open`` per render in whichever
    thread asked for it. fitz's module-level API is thread-safe; only the
    Document/Page objects aren't, and each thread now owns its own short-lived
    Document. Cache hits skip fitz entirely and return instantly, so the win
    over a naked ``fitz.open`` per render is large.

    ``close()`` is non-blocking: it sets a flag and clears the caches. Any
    render still in flight will finish naturally and notice the flag before
    writing back results.
    """

    def __init__(self, path: Path | str, *, max_cache: int = 8) -> None:
        pdf_path = validate_pdf_path(path)
        try:
            with fitz.open(str(pdf_path)) as document:
                if document.needs_pass:
                    raise EncryptedPDFError(
                        f"'{pdf_path.name}' is encrypted or password-protected and cannot be previewed."
                    )
                page_count = int(document.page_count)
                title = (document.metadata or {}).get("title") or pdf_path.stem
        except EncryptedPDFError:
            raise
        except Exception as exc:
            raise PDFOperationError(f"Could not open PDF preview: {pdf_path.name}") from exc

        self.path = pdf_path
        self.page_count = page_count
        self.title = title

        self._closed = False
        self._cache: OrderedDict[tuple[int, float, int], Image.Image] = OrderedDict()
        self._cache_lock = threading.Lock()
        self._max_cache = max(1, int(max_cache))
        self._page_size_cache: dict[int, tuple[float, float]] = {}
        self._text_cache: dict[int, str] = {}

    def page_size(self, page_index: int) -> tuple[float, float]:
        """Return (width, height) in PDF points, cached after first lookup."""

        if self._closed:
            raise PDFOperationError("PDF session is closed.")
        self._check_index(page_index)
        cached = self._page_size_cache.get(page_index)
        if cached is not None:
            return cached
        try:
            with fitz.open(str(self.path)) as document:
                rect = document.load_page(page_index).rect
        except Exception as exc:
            raise PDFOperationError(
                f"Could not inspect page {page_index + 1} of {self.path.name}"
            ) from exc
        size = (float(rect.width), float(rect.height))
        self._page_size_cache[page_index] = size
        return size

    def render(self, page_index: int, zoom: float, rotation: int = 0) -> Image.Image:
        """Render a page, returning a cached image when possible."""

        if zoom <= 0:
            raise ValidationError("Zoom must be greater than zero.")
        if self._closed:
            raise PDFOperationError("PDF session is closed.")
        self._check_index(page_index)
        normalized_rotation = rotation % 360
        key = (page_index, round(float(zoom), 2), normalized_rotation)

        # Fast path: dict.get() is atomic under the GIL — no lock needed.
        cached = self._cache.get(key)
        if cached is not None:
            with self._cache_lock:
                if key in self._cache:
                    self._cache.move_to_end(key)
            return cached

        # Slow path: each thread opens its own document so renders never block
        # each other. fitz.open on a previously-opened path is cheap because
        # the OS keeps the file in its page cache.
        try:
            with fitz.open(str(self.path)) as document:
                if self._closed:
                    raise PDFOperationError("PDF session was closed mid-render.")
                page = document.load_page(page_index)
                matrix = fitz.Matrix(zoom, zoom).prerotate(normalized_rotation)
                pixmap = page.get_pixmap(matrix=matrix, alpha=False)
                image = Image.frombytes(
                    "RGB", (pixmap.width, pixmap.height), pixmap.samples
                )
        except (EncryptedPDFError, ValidationError, PDFOperationError):
            raise
        except Exception as exc:
            raise PDFOperationError(
                f"Could not render page {page_index + 1} of {self.path.name}"
            ) from exc

        if self._closed:
            return image
        with self._cache_lock:
            self._cache[key] = image
            while len(self._cache) > self._max_cache:
                self._cache.popitem(last=False)
        return image

    def is_cached(self, page_index: int, zoom: float, rotation: int = 0) -> bool:
        # Lock-free: dict membership is atomic under the GIL.
        key = (page_index, round(float(zoom), 2), rotation % 360)
        return key in self._cache

    def page_text(self, page_index: int) -> str:
        """Return extractable text for one page, cached after first lookup."""

        if self._closed:
            raise PDFOperationError("PDF session is closed.")
        self._check_index(page_index)
        cached = self._text_cache.get(page_index)
        if cached is not None:
            return cached

        try:
            with fitz.open(str(self.path)) as document:
                if self._closed:
                    raise PDFOperationError("PDF session was closed mid-text extraction.")
                page = document.load_page(page_index)
                text = page.get_text("text") or ""
        except PDFOperationError:
            raise
        except Exception as exc:
            raise PDFOperationError(
                f"Could not extract text from page {page_index + 1} of {self.path.name}"
            ) from exc

        if not self._closed:
            self._text_cache[page_index] = text
        return text

    def search_text(self, query: str, *, max_results: int = 200) -> list[PDFSearchResult]:
        """Search extractable text and return matching pages in reading order."""

        if self._closed:
            raise PDFOperationError("PDF session is closed.")
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValidationError("Enter text to search.")
        if max_results < 1:
            raise ValidationError("Search result limit must be greater than zero.")

        normalized_query = cleaned_query.casefold()
        results: list[PDFSearchResult] = []
        for page_index in range(self.page_count):
            if self._closed:
                raise PDFOperationError("PDF session was closed during search.")
            text = self.page_text(page_index)
            normalized_text = text.casefold()
            first_match = normalized_text.find(normalized_query)
            if first_match == -1:
                continue
            results.append(
                PDFSearchResult(
                    page_index=page_index,
                    page_number=page_index + 1,
                    occurrences=normalized_text.count(normalized_query),
                    snippet=_text_snippet(text, first_match, len(cleaned_query)),
                )
            )
            if len(results) >= max_results:
                break
        return results

    def close(self) -> None:
        # Non-blocking: just mark closed and drop the caches. Any render in
        # flight notices the flag and aborts before caching its result.
        if self._closed:
            return
        self._closed = True
        try:
            self._cache.clear()
        except Exception:
            pass
        try:
            self._page_size_cache.clear()
        except Exception:
            pass
        try:
            self._text_cache.clear()
        except Exception:
            pass

    @property
    def closed(self) -> bool:
        return self._closed

    def _check_index(self, page_index: int) -> None:
        if page_index < 0 or page_index >= self.page_count:
            raise ValidationError(
                f"Page {page_index + 1} is outside this PDF. Total pages: {self.page_count}."
            )

    def __enter__(self) -> "PDFSession":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()


def _text_snippet(text: str, match_start: int, match_length: int, *, radius: int = 58) -> str:
    """Create a compact one-line snippet around a match."""

    start = max(0, match_start - radius)
    end = min(len(text), match_start + match_length + radius)
    snippet = " ".join(text[start:end].split())
    if start > 0:
        snippet = "... " + snippet
    if end < len(text):
        snippet += " ..."
    return snippet or "(match on page)"
