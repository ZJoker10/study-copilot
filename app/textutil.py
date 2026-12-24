"""Text utility functions for the study copilot."""

import re
import unicodedata


def _collapse_ws(text: str) -> str:
    """Collapse runs of whitespace into a single space."""
    return re.sub(r"\s+", " ", text).strip()


def document_display_label(title: str | None, filename: str | None, is_demo: bool) -> str:
    """Human-readable source label: demo lecture short name or uploaded filename."""
    match = re.search(r"Lecture\s+(\d+)", title or "", re.IGNORECASE)
    if is_demo and match:
        return f"Lecture {match.group(1)}"
    return (filename or title or "").strip()


def normalize_text(text: str) -> str:
    """Normalize text: NFKC, curly quote/apostrophe/dash normalization, collapse whitespace, casefold.

    Steps:
    1. Normalize to NFKC.
    2. Replace curly quotes and apostrophes with ASCII equivalents.
    3. Strip surrounding quotes.
    4. Replace em-dash and en-dash with double hyphen.
    5. Casefold.
    6. Collapse whitespace.
    """
    # NFKC normalization
    text = unicodedata.normalize("NFKC", text)
    # Curly quote -> straight quote
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")
    # Strip surrounding quotes
    while text.startswith('"') and text.endswith('"'):
        text = text[1:-1]
    while text.startswith("'") and text.endswith("'"):
        text = text[1:-1]
    # Dash normalization
    text = text.replace("\u2014", "--").replace("\u2013", "-")
    # Casefold
    text = text.casefold()
    # Collapse whitespace
    text = _collapse_ws(text)
    return text


def clean_pdf_text(text: str) -> str:
    """Remove NUL/control characters except newline/tab, fix end-of-line hyphenation, normalize whitespace.

    Steps:
    1. Remove NUL bytes and control characters except \t and \n.
    2. Fix end-of-line hyphenation: remove hyphen at end of line (before \n).
    3. Collapse multiple spaces, but preserve paragraph breaks.
    """
    # Remove NUL and control characters except \t and \n
    text = re.sub(r"[\x00-\x08\x0e-\x1f]", "", text)
    # Fix end-of-line hyphenation: remove hyphen before newline
    text = re.sub(r"-\n", "\n", text)
    # Normalize whitespace (but preserve line structure)
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        line = re.sub(r"[ \t]+", " ", line)  # collapse spaces/tabs
        line = line.strip()
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def _tokenize(text: str) -> list[str]:
    """Simple word tokenizer: casefold, split on whitespace, strip punctuation."""
    # Normalize and casefold
    text = normalize_text(text)
    # Split on whitespace
    tokens = text.split()
    return tokens


def chunk_page_text(text: str, target_words: int = 180, overlap_words: int = 35) -> list[str]:
    """Chunk page text into overlapping word blocks never crossing page boundaries.

    Each returned chunk has approximately target_words words.
    Adjacent chunks overlap by overlap_words words.
    No chunk crosses a page boundary (i.e., we treat the text as within one page).
    """
    tokens = _tokenize(text)
    if not tokens:
        return []

    chunks: list[str] = []
    start = 0
    n = len(tokens)

    while start < n:
        end = min(start + target_words, n)
        chunk_tokens = tokens[start:end]
        chunk_str = " ".join(chunk_tokens)
        chunks.append(chunk_str)
        start += target_words - overlap_words
        if start >= n:
            break
        # Ensure we don't go backwards
        if start <= len(chunks) * (target_words - overlap_words):
            # Realign to avoid infinite loop
            start = max(start, len(chunks) * (target_words - overlap_words))

    return chunks


def wrap_source(doc_id: str, page: int, text: str) -> str:
    """Wrap source text with source tag, escaping < > and removing literal </source>.

    Output format:
        <source doc_id="..." page="N">
        <escaped text>
        </source>

    - Replace < and > with ‹ and › respectively in the body text.
    - Remove any literal `</source` substring.
    """
    # First remove any literal </source substring from input text
    text = text.replace("</source", "")
    # Then escape < > to ‹ ›
    text = text.replace("<", "‹").replace(">", "›")
    # Build the wrapped result
    result = f"<source doc_id=\"{doc_id}\" page=\"{page}\">\n{text}\n</source>"
    return result
