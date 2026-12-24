"""Tests for FTS5-only keyword retrieval."""

from app.agents.retrieval import (
    build_match_query,
    build_source_context,
    search_chunks,
    tokenize_query,
)
from app.db import Database


def _seed(tmp_path):
    db = Database(path=tmp_path / "r.db")
    conn = db.connect()
    conn.execute(
        "INSERT INTO workspaces (id, created_at, last_seen_at) VALUES (1, ?, ?)",
        (db.utcnow(), db.utcnow()),
    )
    conn.execute(
        "INSERT INTO courses (id, workspace_id, title, created_at) VALUES (1, 1, 'CS 210', ?)",
        (db.utcnow(),),
    )
    for doc_id, title, text in [
        ("doc_a", "Asymptotics", "Big-O notation describes an upper bound on growth rate."),
        ("doc_g", "Graphs", "Dijkstra requires all edge weights to be non-negative."),
    ]:
        conn.execute(
            "INSERT INTO documents (id, title, filename, storage_path, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (doc_id, title, f"{doc_id}.pdf", f"{doc_id}.pdf", db.utcnow()),
        )
        conn.execute(
            "INSERT INTO course_documents (course_id, document_id) VALUES (1, ?)", (doc_id,)
        )
        conn.execute(
            "INSERT INTO chunks (chunk_key, document_id, page_number, chunk_index, text) "
            "VALUES (?, ?, 1, 0, ?)",
            (f"{doc_id}:1:0", doc_id, text),
        )
    conn.commit()
    conn.close()
    return db


def test_tokenize_query_and_match_query():
    terms = tokenize_query("What is Dijkstra's algorithm on negative edge weights?")
    assert "dijkstra" in terms
    assert "negative" in terms
    assert "what" not in terms
    assert '"dijkstra"' in build_match_query(terms)
    # FTS5 special characters cannot break the query
    assert '"a"' not in build_match_query(tokenize_query('foo" OR * BAR'))


def test_search_chunks_fts5_ranking(tmp_path):
    db = _seed(tmp_path)
    results = search_chunks(db, 1, "dijkstra negative edge weights")
    assert results
    assert results[0]["doc_id"] == "doc_g"
    assert results[0]["page_number"] == 1
    assert results[0]["score"] > 0
    context = build_source_context(results)
    assert '<source doc_id="doc_g" page="1">' in context
    assert "</source>" in context


def test_search_chunks_course_isolation(tmp_path):
    db = _seed(tmp_path)
    conn = db.connect()
    conn.execute(
        "INSERT INTO documents (id, title, filename, storage_path, created_at) "
        "VALUES ('doc_other', 'Other', 'o.pdf', 'o.pdf', ?)",
        (db.utcnow(),),
    )
    conn.execute(
        "INSERT INTO chunks (chunk_key, document_id, page_number, chunk_index, text) "
        "VALUES ('other:1:0', 'doc_other', 1, 0, 'dijkstra negative edge weights private')"
    )
    conn.commit()
    conn.close()
    results = search_chunks(db, 1, "dijkstra negative")
    assert all(r["doc_id"] != "doc_other" for r in results)
