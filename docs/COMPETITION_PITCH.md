# Study Copilot — Competition Pitch

**Tagline:** Exam prep that fact-checks itself  
**Live app:** <https://study-copilot-xd5s.onrender.com/>  
**Repository:** <https://github.com/ZJoker10/study-copilot> (MIT)

> Deployment note (2026-12-26): code commit `381c800` is pushed fast-forward to `origin/competition/zyrelyx` and `origin/main` (including `508bed2` output-token/error classification, `49da1d5` per-draft quiz repair, and `381c800` atomic/idempotent grade persistence, full-gate repaired-quiz verification, sanitized errors, safe `/health` build id, and truthful UI/traces); CI passed. Live Render deployment of `381c800` was verified at 00:22:11 UTC via `/health` reporting `build: 381c800fd2370552d4507a07accc615645ff89fa`; deployed build `373a050` (app/test code identical to `381c800`) then passed a fresh incognito live-LLM E2E at 00:36–00:38 UTC (observed live model `openai/gpt-oss-20b`, full demo flow, zero browser/network errors; [LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md)). Final 2:13.6 live walkthrough recorded/approved locally at `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4`, not uploaded/published. See [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md) and [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md).

## The problem

Students studying from lecture PDFs get fluent answers that may not be grounded in their notes, citations they cannot verify, and study plans that change without explanation. Generic chat wrappers optimize for a plausible answer; exam prep needs the opposite when evidence is missing: **refuse to show the unverified claim**.

## The insight and the differentiator

Study Copilot puts an **evidence gate** in front of every generated answer, summary, quiz question, and grade:

1. **Deterministic checks run before any LLM judge.** Quotes must appear verbatim on the cited page and belong to the active course. Multi-claim answers map each claim to citations. Grades are checked for rubric index validity, duplicate/out-of-range criteria, and exact point arithmetic.
2. **If deterministic checks fail, the judge is not called.** Answers and grades go to at most one bounded repair; each rejected quiz draft gets its own single bounded repair; then the workflow fails closed. Course summaries use deterministic quote-presence/length/scope checks only (no judge or repair).
3. **Fail closed means visible behavior:** unsupported answers are withheld with pages to read and rephrasing tips; unsupported quiz questions are dropped; unverified course summaries are hidden; rejected grades are not saved and do not change mastery or the study plan.
4. **The fact-checker is a one-click proof, not a claim.** `Test the fact-checker` sends a deliberately false claim paired with a real quote from Lecture 4 page 4 through the same pipeline. The quote check passes; the independent judge rejects the contradiction. No natural generation failure is staged.
5. **Every handoff is inspectable.** Structured trace events carry a stable `kind`, `attempt`, status, latency, model/fallback metadata, claim/citation checks, rubric checks, arithmetic, judge issues, and withholding reasons in SQLite. The UI shows the trace card first in the right column and auto-expands it during a run.

This is more than "RAG with citations": the system withholds or rejects output when the evidence does not clear the gate, and the rejection path is tested, traced, and reproducible.

## What the product does

- **Empty-first three-pane study desk:** Sources (left), Study chat (middle), Study tools (right); tabs on mobile. First visit starts empty with **Upload your PDF** and **Try the demo course**; the demo never auto-loads.
- **PDF ingestion:** validates `%PDF`, size, encryption, page count, and extractable text; derives topics from section headings or at most one validated overview call; verifies the course summary deterministically (with a deterministic extractive fallback when the overview call is unavailable).
- **Grounded Ask:** FTS5 BM25 retrieval over page-aware chunks, citation-backed answers with claim-level mappings, hover/tap quote previews, click-to-highlight source pages.
- **Quiz and fail-closed grading:** 2–6 questions with rubrics and citations; each rejected draft is dropped or gets one repair and re-check (a quiz may return fewer than requested if only the minimum verified survivors remain); grades show a prominent score and **GRADE VERIFIED** scope note ("This checks the grading, not whether your answer was right."); rejected grades are withheld; accepted grades persist verification evidence and update mastery.
- **Adaptive plan:** deterministic planner allocates exactly 60 minutes per day across 1–14 days using weakness-weighted largest-remainder allocation with a 5-minute topic floor when it fits; each new version stores a signed minute-delta diff and plain-English reason. Rejected grades never trigger a replan.
- **Study guide PDF:** deterministic reportlab export from stored verified summary, checked quotes, topic-matched excerpts, mastery, plan, sources, and practice questions with answer key; no extra LLM calls.
- **Operations:** structured traces with additive migrations, `RUN_DEADLINE_S` wall-clock fail-closed deadline, bounded LRU demo cache shared across demo workspaces, security headers/CSP, same-origin/configured-origin check on mutating requests, upload/rate limits, provider retries and fallback model, friendly typed errors.

## How it maps to the judging criteria

| Criterion (weight) | What Study Copilot demonstrates | Inspectable evidence |
|---|---|---|
| **Technical Architecture & Engineering Depth (35%)** | Explicit five-role pipeline over FastAPI/SQLite/FTS5 with Pydantic contracts; deterministic gate before LLM judge; claim-level citations; exact 60-minute planner math; structured trace schema with lifecycle kinds and attempts; async runs with polling and wall-clock deadline; atomic grade+mastery+replan transaction with optional idempotent submission replay; additive migrations; provider fallback; bounded cache; security middleware; no framework magic. | [ARCHITECTURE.md](ARCHITECTURE.md), `app/services.py`, `app/agents/verifier.py`, `app/agents/planner.py`, `app/db.py`, `app/main.py`, 98-test suite |
| **Innovation & Originality (25%)** | Evidence gate that withholds/rejects educational output and grades instead of showing unverified text; claim-to-citation verification; inspectable grade traceability; deliberate-false-claim integrity probe using a real quote; bounded fail-closed repair across answers, quizzes, and grades (with deterministic-only quote checks for summaries). | [ARCHITECTURE.md](ARCHITECTURE.md), `docs/fact-checker-rejection.png`, `tests/evaluation/scenarios.py` |
| **Real-World Utility & Scalability (25%)** | Useful student workflow from upload to verified answer, quiz, grade, adaptive plan, and printable study guide; empty-first UX; free-tier budget awareness and demo caching; honest limits and a concrete production path. | README usage paths, [EVALUATION.md](EVALUATION.md), [ARCHITECTURE.md §11](ARCHITECTURE.md) |
| **Execution & Demo Clarity (15%)** | Working app, deterministic local evaluation report, browser smoke verification, screenshots, click-by-click demo script, setup instructions, and disclosed eligibility/entrant actions. | [EVALUATION.md](EVALUATION.md), [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md), [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) |

## Measured evidence (and what it means)

- **Automated checks (local `competition/zyrelyx` @ `381c800`):** `98 passed` with `env -u PYTHONPATH .venv/bin/python -m pytest -o addopts="" -p no:cacheprovider -q`; `ruff check --no-cache .` clean; `node --check app/static/app.js` clean; GitHub Actions for `381c800` passed.
- **Deterministic evaluation suite (offline, synthetic):** **36 / 36 checks across 8 scenarios** with byte-identical JSON/Markdown reports. These are synthetic guardrail checks using `FakeLLMProvider` against real service/database/planner code. They are **not** live-model accuracy, latency, or benchmark numbers. Details: [EVALUATION.md](EVALUATION.md).
- **Local browser smoke (Playwright, Fake provider):** desktop + mobile checks passed for empty-first start, demo activation, fact-checker rejection, grounded ask, quiz, wrong-answer grading with `GRADE VERIFIED` and plan change, trace events (`verify_grade`, `replan`), reset-to-empty, and mobile tabs, with no console/page/network errors.
- **Real-lecture-PDF browser E2E (`381c800`, local source-driven Fake provider, Dec 26, 2026):** real `L07_linear_classifiers.pdf` upload → verified summary (`Cited quotes checked verbatim`) → cited answer with highlighted source → fresh repeat ask → 2-question quiz → two `GRADE VERIFIED` answers and plan v2 → final verified total `6 / 6` → reload restored persisted quiz → second real lecture `L12_ann.pdf` → mobile check; plus demo cache-hit labelling (`Checked · cached demo result (no fresh model or verifier call)`). No console/page/network errors. Not live Groq or Render.
- **Live observations on deployed `main` @ `8a92a46` (Dec 24–25, 2026):** earlier manual runs exercised real Groq on the live app, including a deliberate-false-claim rejection and an upload → ask → quiz → grade → plan flow on a non-CS PDF. Timings and request counts are recorded in [README.md](../README.md) with dates and marked as historical live observations, separate from the synthetic suite.
- **Live `a7adb01` observation (Dec 25–26, 2026):** a fresh live probe/ask reported `primary_model: openai/gpt-oss-20b` and `fallback_used: false`; `render.yaml` declares `openai/gpt-oss-120b`, so Render env must be verified and the disclosed model aligned.
- **Historical local real-Groq checks on `49da1d5` (`openai/gpt-oss-20b`, Dec 26, 2026; local scripts, not live Render):** quiz count=2 in 3.2 s with 2 verified questions; quiz count=4 in 61.9 s with 2 verified survivors after per-draft repair and judge filtering; quiz→grade `"I don't know."`→plan in ~43 s (attempt-1 missing citations rejected, repair + judge supported, saved 0/7, plan v2); probe+ask in 4.46 s with one 429. Free-tier headers showed 8,000 TPM / 100 requests/day; 429 waits up to 19 s are a residual live risk. Small-sample observations, not a benchmark, and separate from the deployed live E2E report above.

## Honest limitations

- Render free-tier disk is ephemeral; workspaces, uploads, and SQLite state reset on restart/redeploy. Cold starts can take about a minute.
- Workspaces are anonymous HttpOnly cookies with per-process rate limits; no accounts, payments, or long-term storage. Do not upload confidential documents.
- Retrieval is FTS5 keyword search only: no embeddings, hybrid search, or OCR for scanned PDFs.
- The fact-checker probe needs a live judge call; on a cold or quota-exhausted instance it shows a clear error rather than faking a rejection.
- Grading is fail-closed for mechanical errors and LLM-judge rejections, not a guarantee of human-equivalent semantic grading. Quote presence on a page is not semantic fact-checking; semantic support remains the live LLM judge's responsibility.
- Free-tier Groq `openai/gpt-oss-20b` has an 8,000 tokens/minute window observed in headers; multi-call workflows can wait through 429 retries (observed 61.9 s quiz, 43.0 s grade) and can still surface `QUOTA_EXCEEDED` if retries are exhausted. A quiz can return fewer verified questions than requested (2 of 4 observed).
- `render.yaml` declares `openai/gpt-oss-120b` but live responses reported `openai/gpt-oss-20b`; the Render environment was not inspected and must be verified before submission.
- Competition eligibility and entrant-specific obligations are tracked honestly in [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md) and [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md); the repository does not claim eligibility or invent compliance evidence.

## What comes next (production path)

Persistent managed database/object storage, a durable job queue with cancellation and per-tenant quotas, shared rate limiting/cache, authentication and retention controls, OCR + hybrid retrieval behind the same verification gate, and live-model evaluation with published prompts, dates, raw outputs, and human-graded rubrics. None of these are claimed as built today.

## Links

- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Evaluation: [EVALUATION.md](EVALUATION.md)
- Requirements and compliance: [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md)
- Audit and improvement plan: [COMPETITION_AUDIT.md](COMPETITION_AUDIT.md)
- Final demo script: [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md)
- Submission checklist: [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md)
- Overnight final audit (authoritative): [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md)
- Earlier final submission audit (historical): [FINAL_SUBMISSION_AUDIT.md](FINAL_SUBMISSION_AUDIT.md)
- Main README: [../README.md](../README.md)
