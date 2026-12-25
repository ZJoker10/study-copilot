"""FTS5-only keyword retrieval — no embeddings API dependency."""

import re
from typing import Any

from app.db import Database
from app.textutil import normalize_text, wrap_source

MAX_CHUNKS = 6
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "of",
    "to", "in", "on", "for", "with", "at", "by", "from", "as", "and", "or",
    "but", "not", "it", "this", "that", "these", "those", "what", "how", "why",
    "does", "do", "did", "can", "could", "should", "would", "will", "about",
}


def tokenize_query(text: str) -> list[str]:
    """Extract safe alphanumeric query terms (FTS5 punctuation stripped)."""
    normalized = normalize_text(text)
    tokens = re.findall(r"[a-z0-9][a-z0-9_]*", normalized)
    return [t for t in tokens if len(t) >= 2 and t not in STOPWORDS][:12]


def build_match_query(terms: list[str]) -> str:
    """Build a safe FTS5 MATCH expression from tokenized terms."""
    return " OR ".join(f'"{t}"' for t in terms)


def search_chunks(
    db: Database,
    course_id: int | None,
    query: str,
    limit: int = MAX_CHUNKS,
) -> list[dict[str, Any]]:
    """Rank chunks using SQLite FTS5 BM25, with a LIKE fallback.

    Returns dicts with keys: chunk_id, doc_id, document_title, page_number,
    chunk_index, text, score.
    """
    terms = tokenize_query(query)
    conn = db.connect()
    try:
        where = []
        params: list[Any] = []
        if course_id is not None:
            where.append(
                "c.document_id IN (SELECT document_id FROM course_documents WHERE course_id = ?)"
            )
            params.append(course_id)

        if db.fts_available and terms:
            match = build_match_query(terms)
            sql = f"""
                SELECT c.id, c.document_id, c.page_number, c.chunk_index, c.text,
                       d.title AS document_title,
                       bm25(chunks_fts, 1.0) AS score
                FROM chunks_fts
                JOIN chunks c ON c.id = chunks_fts.rowid
                JOIN documents d ON d.id = c.document_id
                WHERE chunks_fts MATCH ? {("AND " + " AND ".join(where)) if where else ""}
                ORDER BY score
                LIMIT ?
            """
            rows = conn.execute(sql, [match, *params, limit]).fetchall()
            # bm25() returns negative values (more negative = better); normalize to descending score
            return [
                {
                    "chunk_id": r["id"],
                    "doc_id": r["document_id"],
                    "document_title": r["document_title"],
                    "page_number": r["page_number"],
                    "chunk_index": r["chunk_index"],
                    "text": r["text"],
                    "score": -float(r["score"]),
                }
                for r in rows
            ]

        # LIKE fallback (lexical-only, no embeddings)
        if terms:
            like_terms = [f"%{t}%" for t in terms]
            like_sql = " OR ".join("c.text LIKE ?" for _ in like_terms)
            full_where = (" AND ".join(where + [f"({like_sql})"])) if where else f"({like_sql})"
            sql = f"""
                SELECT c.id, c.document_id, c.page_number, c.chunk_index, c.text,
                       d.title AS document_title
                FROM chunks c
                JOIN documents d ON d.id = c.document_id
                WHERE {full_where}
                LIMIT ?
            """
            rows = conn.execute(sql, [*params, *like_terms, limit]).fetchall()
            return [
                {
                    "chunk_id": r["id"],
                    "doc_id": r["document_id"],
                    "document_title": r["document_title"],
                    "page_number": r["page_number"],
                    "chunk_index": r["chunk_index"],
                    "text": r["text"],
                    "score": 0.0,
                }
                for r in rows
            ]
        return []
    finally:
        conn.close()


def build_source_context(chunks: list[dict[str, Any]]) -> str:
    """Wrap retrieved chunks as untrusted source excerpts for the LLM."""
    return "\n\n".join(
        wrap_source(c["doc_id"], c["page_number"], c["text"]) for c in chunks
    )


def draft_answer(llm, question: str, source_context: str):
    """Grounded answer drafting owned by the Retrieval agent."""
    from app.contracts import GroundedAnswer
    from app.prompts import SYSTEM_ANSWER

    return llm.generate_structured(
        "answer", SYSTEM_ANSWER, f"QUESTION: {question}\nSOURCES:\n{source_context}",
        GroundedAnswer, max_output_tokens=1200,
    ).parsed


def repair_answer(llm, question: str, issues: list[str], source_context: str):
    """Single repair attempt for a rejected answer, owned by Retrieval."""
    import json

    from app.contracts import GroundedAnswer
    from app.prompts import SYSTEM_REPAIR_ANSWER

    return llm.generate_structured(
        "repair_answer",
        SYSTEM_REPAIR_ANSWER,
        f"ISSUES: {json.dumps(issues)}\nQUESTION: {question}\nSOURCES:\n{source_context}",
        GroundedAnswer, max_output_tokens=1200,
    ).parsed
