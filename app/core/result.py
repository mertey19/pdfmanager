"""Shared result types for PDF operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PDFOperationResult:
    """Summary of a completed PDF operation."""

    operation: str
    output_paths: list[Path] = field(default_factory=list)
    files_processed: int = 0
    pages_processed: int = 0
    message: str = ""

