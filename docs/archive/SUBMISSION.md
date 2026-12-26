# Study Copilot — Devpost Submission

> **Historical archive — Zyrelyx Global AI Hackathon 2026, not active ForgeHacks December 2026 material.** See [README.md](README.md) in this folder for the active ForgeHacks documentation. Links to removed competition-era docs are not maintained.

> **Historical archive (superseded for the Zyrelyx submission).** This draft predates the final competition package, contains older test counts (69), and describes the live `main` build rather than the hardened competition branch. Use [COMPETITION_PITCH.md](COMPETITION_PITCH.md), [ARCHITECTURE.md](ARCHITECTURE.md), [EVALUATION.md](EVALUATION.md), and [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) as the authoritative Devpost source material.

**Tagline:** Exam prep that fact-checks itself

**Live app:** https://study-copilot-xd5s.onrender.com/
**Repository:** https://github.com/ZJoker10/study-copilot
**License:** MIT

## The problem

Students studying from lecture PDFs run into two failures with generic chat assistants:

1. Answers sound confident but are not actually grounded in the notes, and citations are not verifiable.
2. Study plans do not react to what was missed, or they change without explaining why.

Study Copilot is a three-pane source-notebook workspace that answers from your PDFs, grades practice quizzes, and adapts a day-by-day study plan — with an explicit verification gate in front of every answer, summary, quiz question, and grade.

## What it does

- **Sources (left):** active course selector, uploaded PDFs, add-a-PDF with target hint and inline feedback, create-course with validation, study-guide download, reset workspace. Starts empty with **Upload your PDF** and **Try the demo course** buttons. Demo course is CS 210: Algorithms & Data Structures with four original lecture PDFs.
- **Study chat (middle):** short course summary checked against your sources, three suggested questions, grounded answers with numbered citations, and a fact-checker shortcut with live status. Hover or tap a citation to preview the quote; click to open the page with the quote highlighted. If an answer cannot be confirmed, it is withheld and the card shows pages to read and rephrasing tips. Empty courses show clear **Choose a PDF** / **Use the demo course** actions.
- **Study tools (right):** **Study guide PDF** (printable PDF with verified summary, checked quotes, key source excerpts, mastery, plan, sources, and practice questions with answer key), **Quiz** (generate 2–6 questions, write a full answer, see a prominent score, **GRADE VERIFIED**, what was missing, where to read, Next question, and an end-of-quiz verified total with per-question review and retake), **Study plan** (version, plain-English reason, signed minute deltas, topic mastery, day-by-day timeline), **Test the fact-checker**, and **How this was checked** (live status line plus one-click full agent timeline).
- **Mobile:** the three panes become Sources / Study chat / Study tools tabs.
- **Own PDFs:** uploading from the empty screen or while the demo is active creates a new user course and leaves the demo untouched. Uploading while a user course is active adds to that course. Topics and course summary are derived with at most one LLM call per upload; the summary is cached with the document signature, cleared after upload, and hidden if verification fails. If the overview call is unavailable, a deterministic extractive summary from the uploaded pages is verified and stored instead.
- **Live progress:** ask, quiz, grade, plan, and probe run in the background (`?async=1`); the UI polls the run and updates the trace and elapsed time while waiting. Cached demo results return immediately and are shared across demo workspaces.

## Agent handoffs: which use an LLM and which are rule-based

| Handoff | How it works | LLM or rule-based |
|---|---|---|
| Search (`fts5_search`) | SQLite FTS5 BM25 search over page-aware chunks with a LIKE fallback and course isolation. | Rule-based |
| Source wrapping | PDF text is escaped (`<`/`>` → `‹`/`›`, literal `</source` stripped) and wrapped in `<source doc_id page>` tags as untrusted data. | Rule-based |
| Answer draft (`draft_answer`) | Retrieval agent drafts a structured answer with citations. | LLM |
| Citation check | Normalized verbatim quote-on-page check via Pydantic contracts. Runs before any judge. | Rule-based |
| Answer verification (`verify_answer`) | Fresh-context judge checks whether the cited quotes support the answer. | LLM |
| Answer repair | At most one repair attempt (`VERIFY_MAX_ATTEMPTS=2`) after a rejection; if it still fails, the answer is withheld. | LLM |
| Quiz draft (`draft_questions`) | Quiz agent drafts grounded multiple-criterion questions with citations. | LLM |
| Quiz verification (`verify_questions`) | Deterministic citation/quote checks, then a batch LLM judge drops unsupported questions. | Rule-based + LLM |
| Grade draft (`grade_answer`) | Quiz agent scores the student's answer against the rubric with citations. | LLM |
| Grade validation | Rubric index/point arithmetic and citation checks; invalid totals (zero, negative, empty, duplicate criteria) are rejected. | Rule-based |
| Grade verification (`verify_grade`) | Fresh-context judge checks the grading; rejected grades are not saved. | LLM |
| Plan (`replan`, plan diff, why-changed) | Mastery-weighted largest-remainder allocation over up to 14 days; deterministic diff and plain-English reason. | Rule-based |
| Course overview (`overview`) | One upload call for summary + topics; summary citations are verified deterministically and cached with the document signature; unverified summaries are hidden. | LLM draft + rule-based verification |
| Fact-checker probe | Sends a deliberately false claim with a real quoted sentence from Lecture 4 page 4 through the same verification chain; deterministic quote check passes, judge rejects the claim. | Rule-based quote check + LLM judge |
| Orchestrator | Workspace cookie, course selection, uploads, rate limits, cache invalidation, background run executor with live trace updates, run/trace persistence, quota/error mapping. | Rule-based |
| Study guide export | Deterministic reportlab PDF from stored verified summary, checked quotes, topic-matched source excerpts, mastery, plan, sources, and practice questions. | Rule-based |

## Error handling

- **Provider failures:** `LLMTimeout`, `LLMRateLimited`, `LLMUnavailable`, and `LLMInvalidOutput` retry with bounded exponential backoff and map to HTTP 504, 429 (with `Retry-After`), 503, and 502. Missing quota surfaces as `QUOTA_EXCEEDED` while cached demo results remain available.
- **Never show an unconfirmed answer:** failed verification withholds the answer text and returns pages to read plus rephrasing advice. Rejected grades are never saved; rejected quiz questions are dropped; an unverified course summary is not returned.
- **Upload validation:** size/page limits, `%PDF` magic bytes, encryption check, page count, minimum extractable text, and at most 5 documents per course. Invalid files return a clear error.
- **Prompt injection:** PDF text is untrusted data; source tags are escaped, and deterministic citation checks run before any LLM judge, so instructions hidden in a PDF cannot bypass verification.
- **Concurrency and isolation:** SQLite WAL, foreign keys, `busy_timeout`, short `BEGIN IMMEDIATE` transactions, workspace-scoped queries, and read-only endpoints that do not create stray workspaces.
- **Latency:** every action shows live progress and elapsed time while the background run executes; the trace updates as each handoff starts and finishes and records per-handoff latency. Verification is not removed to make requests faster. A timed-out request returns an error instead of an unverified answer.

## How to test

**Live, 60 seconds:** open https://study-copilot-xd5s.onrender.com/ (first load can take about a minute on Render's free tier), click **Try the demo course** to load CS 210, then click **Test the fact-checker** in Study tools (or the chat shortcut, which switches to demo automatically), see **REJECTED** for a deliberately false claim paired with a real quote, click citation [1] to see the quote highlighted, and open **How this was checked → Show full timeline**.

**Live, 3 minutes:** use the course summary and a suggested question in Study chat, ask it, open a numbered citation, generate a 2-question quiz in Study tools, submit a wrong answer, check the score / **GRADE VERIFIED** scope note / **What was missing** / **Where to read**, click **Next question**, finish the quiz to see the verified total and per-question review, and watch the Study plan gain a new version with minute deltas. Download the **Study guide PDF**, run **Test the fact-checker**, and upload your own text-based PDF in Sources.

**Local:**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # set GROQ_API_KEY, or use LLM_PROVIDER=fake offline
.venv/bin/python scripts/build_demo_course.py
env -u PYTHONPATH .venv/bin/python -m pytest -q
env -u PYTHONPATH .venv/bin/ruff check .
node --check app/static/app.js
env -u PYTHONPATH .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The test suite includes adversarial coverage for hidden PDF instructions, invalid rubric totals, cache clearing after upload, unverified summary hiding, withheld answers, workspace scoping, async run lifecycle and failure persistence, cross-workspace demo caching, study-guide PDF content, exam-date validation, and fallback verified summaries.

## Measured evidence

- Local automated checks: 69 tests passed, `ruff check .` clean, `node --check app/static/app.js` clean.
- Local headless Playwright verification with a deterministic fake provider: 28 desktop/mobile checks plus 10 mobile-only checks passed with no console or network errors (async probe progress and cached trace, course creation, PDF upload with fallback summary, invalid-file inline error, study-guide PDF download, quiz grading and end-of-quiz summary/retake, async ask, mobile tabs, needs-upload/needs-demo actions).
- Live notebook-studio E2E on deployed `main` (Dec 25, 2026, real Groq, fresh browser context): page loaded in 2.0 s (warm); async probe 1.3 s (`REJECTED`, trace `check_citation` + `integrity_probe`), cached probe 0.1 s; created `Cell Biology 101`, uploaded `cell_notes.pdf` in 1.1 s (1 overview call, verified summary), downloaded `study-guide-cell-biology-101.pdf` (4027 bytes); suggested-question answer 1.3 s (verified), 2-question quiz 1.8 s, grade 2.3 s (`GRADE VERIFIED` + scope note). Estimated 8 LLM requests, no console errors. Follow-up check: demo study-guide PDF 5174 bytes, trace status `Checked · 2 steps · 1 rejected`.
- Live final real-Groq non-CS nutrition PDF run on deployed `main` (Dec 25, 2026): course creation, upload (1 overview call, summary verified, topics Macronutrients/Micronutrients), suggested question, cited answer with one repair (verified), 2-question quiz, wrong answer graded `0 / 2` and saved with `GRADE VERIFIED`, plan v2 with `Macronutrients +40 min` and `Micronutrients −40 min`, fact-checker probe `REJECTED` (`unsupported`), and invalid `.txt` HTTP 400. No demo content appeared in the user course. Estimated 10 LLM requests for the run (cap: 15).
- Live trace timings from that run (warm): Ask `fts5_search` 1 ms, `draft_answer` 585 ms, `verify_answer` rejected 723 ms, `repair_answer` 814 ms, `verify_answer` ok 499 ms; Quiz `draft_questions` 1125 ms, `verify_questions` 615 ms; Grade `grade_answer` 812 ms, `verify_grade` 346 ms; probe `integrity_probe` rejected 471 ms.
- Live cold start (Dec 24, 2026, fresh browser context): 17.7 s to load after Render woke (two transient 503/405 responses while waking), then HTTP 200; probe verdict `unsupported`.
- Live screenshots: `docs/fact-checker-rejection.png` and `docs/plan-change.png`.

## Libraries and models

- **Backend:** Python 3.12, FastAPI 0.168.4, Uvicorn 0.58.0, httpx 0.29.0, Pydantic 2.14.4, pypdf 7.4.2, python-multipart 0.0.37, SQLite (WAL + FTS5).
- **Frontend:** dependency-free HTML/CSS/JS, textContent-only DOM rendering (no `innerHTML`), Google Fonts (Press Start 2P only for the app name, Space Mono, Nunito Sans).
- **PDFs:** reportlab build script (`scripts/build_demo_course.py`) for the original CS 210 lectures, and reportlab study-guide export (`app/export.py`).
- **Models:** Groq `openai/gpt-oss-120b` by default (strict JSON schema outputs), Gemini `gemini-3.5-flash-lite` as an env-switchable alternative, and a deterministic `fake` provider for offline tests. No embeddings model, vector database, or local model weights are used.

## Limitations (honest)

- Render's free tier has ephemeral disk: uploads, workspaces, and SQLite state are wiped on restart/redeploy; the demo course is restored from the seed bundle. The first load can take about a minute.
- Groq's free tier can be slow or rate-limited; answers can take 20–30 seconds, and quota exhaustion returns a clear error while cached demo results remain available.
- Retrieval is keyword-based (FTS5 BM25), not semantic; rephrasing to match the notes helps.
- No accounts, payments, or long-term storage: workspaces are anonymous HttpOnly cookies with per-workspace and per-IP rate limits. Do not upload confidential documents.
- PDFs must have an extractable text layer; scanned images are rejected rather than OCR'd.
- The fact-checker probe needs a live LLM judge call, so it can fail on a cold or quota-exhausted instance rather than faking a rejection.

## Links

- Live app: https://study-copilot-xd5s.onrender.com/
- Repository: https://github.com/ZJoker10/study-copilot
- README: https://github.com/ZJoker10/study-copilot/blob/main/README.md
