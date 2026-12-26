# Study Copilot — Hackathon Write-up

> **Historical archive — Zyrelyx Global AI Hackathon 2026, not active ForgeHacks December 2026 material.** See [README.md](README.md) in this folder for the active ForgeHacks documentation. Links to removed competition-era docs are not maintained.

> **Historical archive (superseded for the Zyrelyx submission).** This write-up predates the final competition package and does not describe the Phase A–D changes (structured trace kinds, claim-level verification, exact 60-minute planner budgets, grade traceability, hardening, deterministic evaluation). Authoritative documents: [COMPETITION_PITCH.md](COMPETITION_PITCH.md), [ARCHITECTURE.md](ARCHITECTURE.md), [EVALUATION.md](EVALUATION.md), [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md), [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md), and the main [README](../README.md).

**Tagline:** Exam prep that fact-checks itself

## Problem

Students preparing for exams with lecture PDFs face two failure modes: answers that sound plausible but are not grounded in their notes, and study plans that change without explanation. Most chatbot wrappers give neither verifiable citations nor an auditable reason for schedule changes.

## Approach

Study Copilot is a five-agent pipeline over uploaded PDFs and an original CS 210 demo course, presented as a three-pane source notebook:

1. **Retrieval** uses SQLite FTS5 BM25 keyword search over page-aware chunks with a LIKE fallback, then drafts a grounded answer with citations. No embedding API is required, keeping retrieval cheap and deterministic on free tiers.
2. **Quiz** generates grounded questions with rubrics and citations, grades student answers, and repairs rejected grades or questions using strict JSON schemas.
3. **Verifier** checks every normalized quote verbatim against the cited page and checks rubric arithmetic *before* calling an LLM judge in a fresh context. If a deterministic check fails, the LLM is not called. One repair attempt is allowed (`VERIFY_MAX_ATTEMPTS=2`); rejected answers are withheld, rejected questions are dropped, rejected grades are never saved, and unverified course summaries are hidden.
4. **Planner** is pure deterministic Python: mastery-weighted largest-remainder allocation across up to 14 days, plus a plan diff and human-readable "why it changed" text.
5. **Orchestrator** manages active courses and uploads, derives topics from PDF headings (or one validated LLM call per upload, including the verified course summary), runs ask/quiz/grade/plan/probe in a background executor with live trace updates, persists runs and per-handoff trace events in SQLite, maps provider quota errors to friendly messages, caches demo results by document signature across demo workspaces, and enforces workspace and IP rate limits. A deterministic reportlab exporter (`app/export.py`) turns stored verified data into a printable study-guide PDF without extra LLM calls.

The interface puts sources on the left, study chat in the middle, and study tools on the right (Study guide PDF, Quiz, Study plan, Test the fact-checker, and How this was checked). On mobile those become tabs. Numbered citations preview the quote on hover/tap and open the page with the quote highlighted on click. Verified answers, the checked course summary, the end-of-quiz verified total with per-question review, and the grade scope note ("This checks the grading, not whether your answer was right.") make clear what was actually verified. Upload and course forms show inline feedback, file size, and the target course, and empty courses offer one-click actions to upload or switch to the demo.

## Security and robustness

- Source excerpts are wrapped as untrusted data: literal `</source` is stripped and angle brackets are escaped so PDF text cannot break out of the prompt wrapper or instruct the judge to pass a fabricated citation.
- Structured outputs are validated via Pydantic v2; HTTP timeouts, 429s, 5xx, and malformed outputs map to typed errors with bounded exponential backoff.
- Uploads enforce size, magic bytes, encryption, page count, and extractable-text thresholds.
- SQLite WAL, foreign keys, `busy_timeout`, and short `BEGIN IMMEDIATE` transactions protect concurrent reads and writes.
- Read-only endpoints (`/api/runs/latest`, `/api/runs/{id}`, `/api/sources/.../pages/...`) do not mint workspaces, so the first page load cannot race itself into a stray workspace session.

## Cost, quota, and latency

On Groq's FREE tier (10 RPM, 100 RPD, 8K TPM, 200K TPD), a full uncached demo flow uses ~7 LLM requests and ~13K tokens, supporting ~12–14 full demo runs per day. Repeated demo answers, quizzes, and the deterministic probe are cached across demo workspaces and keyed by the course's document signature, so cached runs make no LLM calls and uploads never leave stale cached results behind. Uploads make at most one LLM call for the verified summary/topics; if that call is unavailable, a deterministic extractive summary from the uploaded pages is verified and stored instead.

Some uncached requests take longer than 25 seconds: an answer runs a draft call plus an independent judge call, and the free tier can queue, retry 429s, or cold-start on Render. Verification is kept intact; instead, ask/quiz/grade/plan/probe run in the background and the UI polls the run, showing live trace steps and elapsed time while waiting. The trace records per-handoff latency as each step finishes. Provider quota errors surface as clear messages with `Retry-After`.

## Honest verification demo

**Test the fact-checker** (`SYSTEM_SCAN.EXE`) submits a deliberately false claim ("Dijkstra's algorithm remains correct on graphs with negative edge weights because it always settles the closest unsettled vertex first.") together with a real quoted sentence from lecture 4 page 4. Deterministic citation checking passes; the LLM judge rejects the claim as unsupported and shows `REJECTED`, with the quote highlighted when the citation is opened. Use this explicit probe for the rejection demo; do not rely on a natural rejection in Ask. No natural generation failure is staged.

Live screenshots: `docs/fact-checker-rejection.png` (deliberate false claim rejected) and `docs/plan-change.png` (plan version change with signed minute deltas after a wrong quiz answer).

In the final live non-CS nutrition PDF run, the Ask path also genuinely exercised reject-then-repair: the first draft was rejected by the Verifier, the single repair passed, and the answer was shown only after verification. The user course used 10 estimated LLM requests total for the full upload/ask/quiz/grade/probe E2E, with no demo content appearing.

## What we would improve next

Server-sent streaming instead of polling for trace updates, per-workspace API keys, semantic/hybrid retrieval, and spaced-repetition scheduling driven by answer latency.
