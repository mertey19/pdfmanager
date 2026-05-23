"""Robust parser for user-facing 1-based page ranges."""

from __future__ import annotations

import re

from app.exceptions.pdf_toolkit_exception import PageRangeError

TOKEN_PATTERN = re.compile(r"^\d+(?:-\d+)?$")


def parse_page_ranges(
    raw_ranges: str,
    total_pages: int,
    *,
    zero_based: bool = True,
    dedupe: bool = True,
) -> list[int]:
    """Parse a range like ``1-3, 5, 8-10`` into page indexes.

    Users enter 1-based page numbers. By default, the result is converted to
    0-based indexes for pypdf. Duplicate pages are removed while preserving the
    first occurrence.
    """

    if total_pages < 1:
        raise PageRangeError("PDF has no pages to select.")
    text = (raw_ranges or "").strip()
    if not text:
        raise PageRangeError("Enter at least one page or page range.")

    pages: list[int] = []
    seen: set[int] = set()
    for token in [part.strip() for part in text.split(",")]:
        if not token:
            raise PageRangeError("Page range contains an empty value.")
        if not TOKEN_PATTERN.fullmatch(token):
            raise PageRangeError(f"Invalid page range value: {token}")

        if "-" in token:
            start_text, end_text = token.split("-", 1)
            start = int(start_text)
            end = int(end_text)
        else:
            start = end = int(token)

        if start < 1 or end < 1:
            raise PageRangeError("Page numbers must be 1 or greater.")
        if start > end:
            raise PageRangeError(f"Reversed page range is not allowed: {token}")
        if end > total_pages:
            raise PageRangeError(
                f"Page {end} is outside this PDF. Total pages: {total_pages}."
            )

        for page in range(start, end + 1):
            if dedupe and page in seen:
                continue
            seen.add(page)
            pages.append(page - 1 if zero_based else page)

    return pages


def parse_page_range_groups(
    raw_ranges: str,
    total_pages: int,
    *,
    zero_based: bool = True,
) -> list[tuple[str, list[int]]]:
    """Parse ranges into separate groups for split operations.

    ``1-3, 5`` becomes ``[("1-3", [0, 1, 2]), ("5", [4])]`` when
    ``zero_based`` is true.
    """

    if total_pages < 1:
        raise PageRangeError("PDF has no pages to split.")
    text = (raw_ranges or "").strip()
    if not text:
        raise PageRangeError("Enter at least one page or page range.")

    groups: list[tuple[str, list[int]]] = []
    for token in [part.strip() for part in text.split(",")]:
        if not token:
            raise PageRangeError("Page range contains an empty value.")
        if not TOKEN_PATTERN.fullmatch(token):
            raise PageRangeError(f"Invalid page range value: {token}")

        if "-" in token:
            start_text, end_text = token.split("-", 1)
            start = int(start_text)
            end = int(end_text)
            label = f"{start}-{end}"
        else:
            start = end = int(token)
            label = str(start)

        if start < 1 or end < 1:
            raise PageRangeError("Page numbers must be 1 or greater.")
        if start > end:
            raise PageRangeError(f"Reversed page range is not allowed: {token}")
        if end > total_pages:
            raise PageRangeError(
                f"Page {end} is outside this PDF. Total pages: {total_pages}."
            )

        indexes = [page - 1 if zero_based else page for page in range(start, end + 1)]
        groups.append((label, indexes))

    return groups
