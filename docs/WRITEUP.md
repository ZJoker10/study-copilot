# Study Copilot — Hackathon Write-up

## Problem

Students preparing for exams with lecture PDFs face two failure modes: answers that sound plausible but are not grounded in their notes, and study plans that change without explanation. Most chatbot wrappers give neither verifiable citations nor an auditable reason for schedule changes.

## Approach

Study Copilot is a five-agent pipeline over uploaded PDFs and an original CS 210 demo course:

1. **Retrieval** uses SQLite FTS5 BM25 keyword search over page-aware chunks with a LIKE fallback. No embedding API is required, keeping the app cheap and deterministic on free tiers.
2. **Quiz** generates grounded questions with rubrics and citations, and grades student answers using strict JSON schemas.
3. **Verifier** checks every normalized quote verbatim against the cited page *before* calling an LLM judge in a fresh context. If the deterministic check fails, the LLM is not called. One repair attempt is allowed (`VERIFY_MAX_ATTEMPTS=2`); rejected answers are withheld, rejected questions are dropped, and rejected grades are never saved.
4. **Planner** is pure deterministic Python: mastery-weighted largest-remainder allocation across up to 14 days, plus a plan diff and human-readable "why it changed" text.
5. **Orchestrator** manages active courses and uploads, derives topics from PDF headings (or one validated LLM call), persists runs and per-handoff trace events in SQLite, maps provider quota errors to friendly messages, caches demo-course results, and enforces workspace and IP rate limits.

Every handoff appears in the right-hand `AGENT_TRACE.EXE` panel with latency, status, and expandable details where available. Citations open a `SOURCE_PEEK.EXE` window showing the exact verbatim quote.

## Security and robustness

- Source excerpts are wrapped as untrusted data: literal `</source` is stripped and angle brackets are escaped so PDF text cannot break out of the prompt wrapper.
- Structured outputs are validated via Pydantic v2; HTTP timeouts, 429s, 5xx, and malformed outputs map to typed errors with bounded exponential backoff.
- Uploads enforce size, magic bytes, encryption, page count, and extractable-text thresholds.
- SQLite WAL, foreign keys, `busy_timeout`, and short `BEGIN IMMEDIATE` transactions protect concurrent reads and writes.

## Cost and quota

On Groq's FREE tier (10 RPM, 100 RPD, 8K TPM, 200K TPD), a full uncached demo flow uses ~7 requests and ~13K tokens, supporting ~12–14 full demo runs per day. Repeated demo answers and quizzes are cached per workspace and keyed by the course's document signature, so cached runs make no LLM calls and uploads never leave stale cached results behind. Clear quota messages appear when the limit is hit.

## Honest verification demo

The **Test the fact-checker** tab (`SYSTEM_SCAN.EXE`) submits a deliberately false claim ("Dijkstra's algorithm remains correct on graphs with negative edge weights because it always settles the closest unsettled vertex first.") together with a real quoted sentence from lecture 4 page 4. Deterministic citation checking passes; the LLM judge correctly rejects the claim as unsupported and shows `REJECTED`. Use this explicit probe for the rejection demo; do not rely on a natural rejection in Ask. No natural generation failure is staged.

## What we would improve next

Background execution with a ThreadPoolExecutor and streaming trace updates, per-workspace API keys, and spaced-repetition scheduling driven by answer latency.
