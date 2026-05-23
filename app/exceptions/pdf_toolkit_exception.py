"""Typed exceptions used across PDF Toolkit Pro."""


class PDFToolkitError(Exception):
    """Base class for user-facing PDF Toolkit errors."""


class ValidationError(PDFToolkitError):
    """Raised when user input or filesystem state is invalid."""


class PageRangeError(ValidationError):
    """Raised when a page range cannot be parsed safely."""


class EncryptedPDFError(PDFToolkitError):
    """Raised when a PDF is encrypted and cannot be processed."""


class PDFOperationError(PDFToolkitError):
    """Raised when a PDF operation fails after validation."""

