"""Tests for user-facing page range parsing."""

from __future__ import annotations

import pytest

from app.core.page_range_parser import parse_page_range_groups, parse_page_ranges
from app.exceptions.pdf_toolkit_exception import PageRangeError


def test_parse_page_ranges_converts_to_zero_based_indexes() -> None:
    assert parse_page_ranges("1-3, 5, 8-10", total_pages=10) == [0, 1, 2, 4, 7, 8, 9]


def test_parse_page_ranges_can_return_user_page_numbers() -> None:
    assert parse_page_ranges("2,4-5", total_pages=6, zero_based=False) == [2, 4, 5]


def test_parse_page_ranges_deduplicates_while_preserving_order() -> None:
    assert parse_page_ranges("1, 2, 2, 1-3", total_pages=5) == [0, 1, 2]


@pytest.mark.parametrize("raw", ["", "0", "-1", "1--2", "5-2", "2, ,3", "abc"])
def test_parse_page_ranges_rejects_invalid_input(raw: str) -> None:
    with pytest.raises(PageRangeError):
        parse_page_ranges(raw, total_pages=5)


def test_parse_page_ranges_rejects_pages_outside_pdf() -> None:
    with pytest.raises(PageRangeError, match="Total pages: 3"):
        parse_page_ranges("1-4", total_pages=3)


def test_parse_page_range_groups_keeps_split_groups() -> None:
    assert parse_page_range_groups("1-2, 4", total_pages=5) == [("1-2", [0, 1]), ("4", [3])]

