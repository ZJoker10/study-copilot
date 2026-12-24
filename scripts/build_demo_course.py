"""Build the original CS 210 demo course PDFs and seed bundle (FTS5-only)."""

import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Settings  # noqa: E402
from app.pdfutil import extract_pdf  # noqa: E402
from app.textutil import chunk_page_text, normalize_text  # noqa: E402

LECTURES = [
    ("doc_demo_asymptotics", "Lecture 1: Asymptotic Analysis", "lecture_1_asymptotics.md"),
    ("doc_demo_sorting", "Lecture 2: Sorting and Quicksort", "lecture_2_sorting.md"),
    ("doc_demo_trees", "Lecture 3: Binary Search Trees and AVL Trees", "lecture_3_trees.md"),
    ("doc_demo_graphs", "Lecture 4: Graph Algorithms and Shortest Paths", "lecture_4_graphs.md"),
]

TOPICS = [
    {"name": "Asymptotic Analysis", "position": 0, "pages_hint": "Lecture 1, pages 1-4"},
    {"name": "Sorting and Quicksort", "position": 1, "pages_hint": "Lecture 2, pages 1-4"},
    {"name": "Binary Search Trees and AVL Trees", "position": 2, "pages_hint": "Lecture 3, pages 1-4"},
    {"name": "Graphs and Shortest Paths", "position": 3, "pages_hint": "Lecture 4, pages 1-4"},
]

PROBE = {
    "claim": (
        "Dijkstra's algorithm remains correct on graphs with negative edge weights "
        "because it always settles the closest unsettled vertex first."
    ),
    "citation": {
        "doc_id": "doc_demo_graphs",
        "page": 4,
        "quote": "Dijkstra's algorithm requires all edge weights to be non-negative.",
    },
}

SUMMARY = {
    "text": (
        "This course covers asymptotic analysis, sorting and quicksort, binary search trees "
        "and AVL trees, and graph algorithms including shortest paths and Dijkstra's algorithm."
    ),
    "citations": [
        {
            "doc_id": "doc_demo_asymptotics",
            "page": 1,
            "quote": (
                "Asymptotic analysis focuses on how the running time or memory usage behaves "
                "as the input size n grows without bound."
            ),
        },
        {
            "doc_id": "doc_demo_sorting",
            "page": 1,
            "quote": "Insertion sort builds a sorted prefix of the array one element at a time.",
        },
        {
            "doc_id": "doc_demo_trees",
            "page": 1,
            "quote": (
                "A binary search tree is a binary tree in which every node stores a key, "
                "and for each node all keys in its left subtree are smaller than the node's key"
            ),
        },
        {
            "doc_id": "doc_demo_graphs",
            "page": 4,
            "quote": "Dijkstra's algorithm requires all edge weights to be non-negative.",
        },
    ],
}


def parse_pages(markdown: str) -> list[list[str]]:
    """Split markdown into exactly four pages of cleaned text lines."""
    raw_pages = markdown.split("<!-- page -->")
    if len(raw_pages) != 4:
        raise ValueError(f"Expected 4 pages, got {len(raw_pages)}")
    pages = []
    for raw in raw_pages:
        lines = []
        for line in raw.splitlines():
            text = line.strip()
            if not text:
                lines.append("")
                continue
            if text.startswith("## "):
                text = text[3:].strip()
            elif text.startswith("# "):
                text = text[2:].strip()
            lines.append(text)
        pages.append(lines)
    return pages


def wrap_lines(lines: list[str], max_chars: int = 92) -> list[str]:
    """Simple word wrapping that keeps sentences readable when extracted."""
    out = []
    for line in lines:
        if not line:
            out.append("")
            continue
        words = line.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) > max_chars and current:
                out.append(current)
                current = word
            else:
                current = candidate
        if current:
            out.append(current)
    return out


def render_pdf(title: str, pages: list[list[str]]) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=LETTER)
    width, height = LETTER
    margin = 54
    for page_lines in pages:
        pdf.setFont("Helvetica-Bold", 14)
        y = height - margin
        pdf.drawString(margin, y, title)
        y -= 26
        pdf.setFont("Helvetica", 10)
        for line in wrap_lines(page_lines):
            if y < margin:
                raise ValueError(f"Page overflow in {title}: reduce content")
            if line:
                pdf.drawString(margin, y, line)
            y -= 14
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def main() -> None:
    settings = Settings()
    source_dir = settings.SEED_DIR / "demo_source"
    pdf_dir = settings.SEED_DIR / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)

    documents = []
    total_chunks = 0
    for doc_id, title, filename in LECTURES:
        markdown = (source_dir / filename).read_text(encoding="utf-8")
        pages = parse_pages(markdown)
        pdf_bytes = render_pdf(title, pages)
        pdf_path = pdf_dir / filename.replace(".md", ".pdf")
        pdf_path.write_bytes(pdf_bytes)

        extracted = extract_pdf(
            pdf_bytes,
            pdf_path.name,
            max_bytes=settings.MAX_UPLOAD_BYTES,
            max_pages=settings.MAX_PDF_PAGES,
        )
        if len(extracted) != 4:
            raise ValueError(f"{doc_id}: expected 4 extracted pages, got {len(extracted)}")

        page_records = []
        chunk_records = []
        for page_number, text in enumerate(extracted, start=1):
            page_records.append({"page_number": page_number, "text": text})
            for chunk_index, chunk_text in enumerate(chunk_page_text(text)):
                chunk_records.append(
                    {
                        "chunk_key": f"{doc_id}:{page_number}:{chunk_index}",
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                        "text": chunk_text,
                    }
                )
                total_chunks += 1

        documents.append(
            {
                "id": doc_id,
                "title": title,
                "filename": pdf_path.name,
                "pdf_path": f"pdfs/{pdf_path.name}",
                "sha256": hashlib.sha256(pdf_bytes).hexdigest(),
                "size_bytes": len(pdf_bytes),
                "page_count": len(extracted),
                "pages": page_records,
                "chunks": chunk_records,
            }
        )

    graphs = next(d for d in documents if d["id"] == PROBE["citation"]["doc_id"])
    probe_page = next(
        p["text"] for p in graphs["pages"] if p["page_number"] == PROBE["citation"]["page"]
    )
    if normalize_text(PROBE["citation"]["quote"]) not in normalize_text(probe_page):
        raise ValueError("Probe quote missing from doc_demo_graphs page 4 after PDF extraction")

    for citation in SUMMARY["citations"]:
        summary_doc = next(d for d in documents if d["id"] == citation["doc_id"])
        summary_page = next(
            p["text"] for p in summary_doc["pages"] if p["page_number"] == citation["page"]
        )
        if normalize_text(citation["quote"]) not in normalize_text(summary_page):
            raise ValueError(
                f"Summary quote missing from {citation['doc_id']} page {citation['page']}"
            )

    bundle = {
        "course": {"title": "CS 210: Algorithms & Data Structures", "is_demo": True},
        "documents": documents,
        "topics": TOPICS,
        "probe": PROBE,
        "summary": SUMMARY,
        "retrieval": "fts5_only",
    }
    out_path = settings.SEED_DIR / "demo_course.json"
    out_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Built {len(documents)} docs, "
        f"{sum(d['page_count'] for d in documents)} pages, {total_chunks} chunks; "
        f"probe verified on {PROBE['citation']['doc_id']} page {PROBE['citation']['page']}; "
        f"embeddings skipped (FTS5-only retrieval); wrote {out_path}"
    )


if __name__ == "__main__":
    main()
