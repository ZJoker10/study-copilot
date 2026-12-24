"""PDF extraction utilities for the study copilot."""

import re
from io import BytesIO
from typing import List

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class PDFTooLarge(Exception):
    """Raised when PDF exceeds size limit."""


class PDFNotPDF(Exception):
    """Raised when file does not have %PDF magic bytes."""


class PDFEncrypted(Exception):
    """Raised when PDF is encrypted."""


class PDFScanned(Exception):
    """Raised when PDF appears to be scanned (no extractable text)."""


class PDFTooManyPages(Exception):
    """Raised when PDF has more pages than allowed."""


class PDFUnreadable(Exception):
    """Raised when PDF cannot be read."""


def _check_pdf_magic(data: bytes) -> None:
    """Verify the PDF magic bytes. Raises PDFNotPDF if missing."""
    if not data.startswith(b"%PDF"):
        raise PDFNotPDF("File does not start with %PDF magic bytes.")


def extract_pdf(data: bytes, filename: str, max_bytes: int, max_pages: int) -> List[str]:
    """Extract page texts from a PDF byte payload.

    Args:
        data: Raw PDF bytes.
        filename: Original filename (for error messages).
        max_bytes: Maximum allowed file size in bytes.
        max_pages: Maximum allowed page count.

    Returns:
        List of page text strings (one per page), cleaned and normalized.

    Raises:
        PDFTooLarge: If data exceeds max_bytes.
        PDFNotPDF: If %PDF magic is missing.
        PDFEncrypted: If the PDF is encrypted.
        PDFTooManyPages: If page count exceeds max_pages.
        PDFScanned: If total extracted text is < 50 chars (likely scanned).
        PDFUnreadable: If the PDF cannot be read for any other reason.
    """
    # Size check
    if len(data) > max_bytes:
        raise PDFTooLarge(
            f"PDF size {len(data)} bytes exceeds limit of {max_bytes} bytes."
        )

    # Magic check
    _check_pdf_magic(data)

    try:
        reader = PdfReader(BytesIO(data))
    except PdfReadError as e:
        raise PDFUnreadable(f"Could not read PDF: {e}") from e

    # Encrypted check
    if reader.is_encrypted:
        raise PDFEncrypted("PDF is encrypted.")

    page_count = len(reader.pages)

    # Page count check
    if page_count > max_pages:
        raise PDFTooManyPages(
            f"PDF has {page_count} pages, exceeding limit of {max_pages}."
        )

    page_texts: List[str] = []

    for i, page in enumerate(reader.pages):
        try:
            raw_text = page.extract_text() or ""
        except Exception:
            raise PDFUnreadable(f"Could not extract text from page {i + 1}.") from None

        # Clean the text
        text = _clean_page_text(raw_text)

        # Check for scanned PDF (total < 50 chars across all pages so far)
        # We'll check after all pages, but track if very short
        page_texts.append(text)

    # Scanned check: total extracted text < 50 chars
    total_chars = sum(len(t) for t in page_texts)
    if total_chars < 50:
        raise PDFScanned(
            "PDF appears to be scanned or contains no extractable text (total < 50 chars)."
        )

    return page_texts


def _clean_page_text(text: str) -> str:
    """Clean a single page's extracted text: remove controls, fix hyphens, normalize whitespace."""
    # Remove NUL and control characters except \t and \n
    text = re.sub(r"[\x00-\x08\x0e-\x1f]", "", text)
    # Fix end-of-line hyphenation: remove hyphen before newline
    text = re.sub(r"-\n", "\n", text)
    # Normalize whitespace: collapse runs of spaces/tabs, but preserve line structure
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        line = re.sub(r"[ \t]+", " ", line)
        line = line.strip()
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)
