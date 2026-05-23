"""Read basic PDF and file metadata."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.utils.formatters import format_bytes
from app.utils.validators import validate_pdf_path


def read_pdf_metadata(path: Path | str) -> dict[str, Any]:
    """Return file and document metadata, including encryption status."""

    pdf_path = validate_pdf_path(path)
    encrypted = False
    page_count: int | str = "Unavailable"
    metadata: dict[str, Any] = {}

    try:
        reader = PdfReader(str(pdf_path))
        encrypted = bool(reader.is_encrypted)
        if not encrypted:
            page_count = len(reader.pages)
            doc_info = reader.metadata or {}
            metadata = {
                "title": getattr(doc_info, "title", None),
                "author": getattr(doc_info, "author", None),
                "subject": getattr(doc_info, "subject", None),
                "creator": getattr(doc_info, "creator", None),
                "producer": getattr(doc_info, "producer", None),
                "creation_date": getattr(doc_info, "creation_date", None),
                "modification_date": getattr(doc_info, "modification_date", None),
            }
    except PdfReadError:
        metadata["error"] = "Invalid or corrupted PDF"

    stat = pdf_path.stat()
    return {
        "file_name": pdf_path.name,
        "file_path": str(pdf_path),
        "file_size": format_bytes(stat.st_size),
        "file_size_bytes": stat.st_size,
        "total_page_count": page_count,
        "encrypted": encrypted,
        "title": _clean(metadata.get("title")),
        "author": _clean(metadata.get("author")),
        "subject": _clean(metadata.get("subject")),
        "creator": _clean(metadata.get("creator")),
        "producer": _clean(metadata.get("producer")),
        "creation_date": _clean(metadata.get("creation_date")),
        "modification_date": _clean(metadata.get("modification_date")),
        "error": metadata.get("error", ""),
    }


def _clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value)

