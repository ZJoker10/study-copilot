"""Tests for the built demo course seed bundle."""

import json
from pathlib import Path

from app.textutil import normalize_text

SEED = Path(__file__).resolve().parent.parent / "seed" / "demo_course.json"


def test_demo_course_bundle():
    assert SEED.exists()
    data = json.loads(SEED.read_text(encoding="utf-8"))
    assert data["course"]["title"] == "CS 210: Algorithms & Data Structures"
    assert data["retrieval"] == "fts5_only"
    assert len(data["documents"]) == 4
    assert sum(d["page_count"] for d in data["documents"]) == 16
    assert all(len(d["pages"]) == 4 and d["chunks"] for d in data["documents"])
    for doc in data["documents"]:
        pdf = SEED.parent / doc["pdf_path"]
        assert pdf.exists() and pdf.read_bytes().startswith(b"%PDF")


def test_demo_probe_quote_on_page_4():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    citation = data["probe"]["citation"]
    graphs = next(d for d in data["documents"] if d["id"] == citation["doc_id"])
    page4 = next(p["text"] for p in graphs["pages"] if p["page_number"] == citation["page"])
    assert normalize_text(citation["quote"]) in normalize_text(page4)
