# Study Copilot

**Exam prep that fact-checks itself.** A multi-agent exam-prep app that answers questions from your PDFs only after verifying cited quotes, generates graded quizzes, and adapts your study plan to what you got wrong.

**[Try the live app → https://study-copilot-xd5s.onrender.com/](https://study-copilot-xd5s.onrender.com/)** · **[Source on GitHub →](https://github.com/ZJoker10/study-copilot)**

On Render's free tier the service spins down after inactivity, so the first load (and the first fact-checker run) can take about a minute. Answers and quiz generation can take 20–30 seconds when the free-tier model queue is busy; each action shows live progress and the trace updates while it runs.

[![CI](https://github.com/ZJoker10/study-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/ZJoker10/study-copilot/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 60-second path: watch the fact-checker reject a false claim

1. Open the [live app](https://study-copilot-xd5s.onrender.com/). The app starts on an empty screen with two buttons: **Upload your PDF** and **Try the demo course**. If Render was asleep, the first load can take up to about a minute.
2. Click **Try the demo course** (or **Test the fact-checker**, which switches to the demo automatically). The **CS 210: Algorithms & Data Structures** demo course loads with four lecture PDFs.
3. In the right **Study tools** pane (also reachable from the **Study chat** shortcut), click **Test the fact-checker**. It sends a **deliberately false claim** ("Dijkstra's algorithm remains correct on graphs with negative edge weights…") together with a **real quoted sentence** from Lecture 4, page 4 through the same verification pipeline as real answers.
4. The deterministic quote check passes; the independent LLM judge catches the contradiction and the card shows **REJECTED** with the judge's issue. Click citation **[1]** to open the source page with the quoted sentence highlighted.
5. Under **How this was checked** (first card in Study tools), read the live status line and click **Show full timeline** to see every handoff with its latency.

No natural generation failure is staged: the contradiction is deliberate and the quote is real.

## 3-minute path: summary, answer, quiz, plan, own PDF

1. **Demo desk.** Left: **Sources** (course selector, PDFs, upload, create course, study-guide download). Middle: **Study chat** with a short **course summary** checked against your sources, numbered citations, and three suggested questions. Right: **Study tools** with **Study guide PDF**, **Quiz**, **Study plan**, **Test the fact-checker**, and **How this was checked**. On narrow screens these become three tabs.
2. **Citations.** Hover or tap a numbered citation (`[1]`, `[2]`, …) to preview the quoted sentence. Click it to open the page with the quote highlighted.
3. **Ask.** Click a suggested question (built from real section headings, never from the file name or "apply to a new problem") and submit **Ask my notes**. A verified answer appears with numbered citations and a **VERIFIED** stamp. If a draft fails verification twice, the answer is withheld and the card says **I couldn't confirm this from your notes** with pages to read and rephrasing tips — the unverified answer is never shown.
4. **Quiz.** In **Quiz**, choose 2 questions and click **Generate quiz**. Answer one wrong on purpose (for example "Any weights work, including negative ones.") and submit. The score is shown prominently with a **GRADE VERIFIED** stamp and the note "This checks the grading, not whether your answer was right." You get feedback on **What was missing** and **Where to read**, plus a clear **Next question** button. Rejected grades are not saved. At the end, a quiz summary shows the verified total, a per-question review, and a **Retake this quiz** button.
5. **Plan.** The **Study plan** card updates to a new version with plain-English reason text and signed minute deltas under **What moved after the quiz**, topic mastery bars, and the day-by-day timeline.
6. **Study guide PDF.** Click **Download summary PDF** in **Study tools** (or **Download study guide PDF** in **Sources**) to get a printable PDF with the verified course summary, checked quotes, topic-matched key source excerpts, topics and mastery, the study plan, sources, and practice questions with an answer key. It is built deterministically from stored verified data with no extra LLM calls.
7. **Fact-checker and trace.** Run **Test the fact-checker** as in the 60-second path; open **How this was checked** for the live status line and one-click full timeline. From an empty screen, clicking **Test the fact-checker** automatically switches to the demo course first. On a user course, the fact-checker always runs on the demo course and leaves your course untouched.
8. **Your own PDF.** In **Sources**, create a course (title + optional exam date) and upload a text-based PDF. Uploading from the empty screen or while the demo is active starts a new course of your own and leaves the demo untouched. Uploading while a user course is active adds to that course. The upload makes at most one LLM call for a verified course summary/topics and hides the summary if verification fails; if the overview call is unavailable, a deterministic extractive summary from the uploaded pages is verified and stored instead. Example chips are built from that course's topics (from real section headings) with no extra LLM calls. Invalid files (for example a `.txt`) show a clear inline error, and the upload form shows the target course, file size, and progress. **Reset workspace** returns to the empty start screen; your own uploads and courses are cleared, and the demo course is not restored until you explicitly click **Try the demo course** or **Test the fact-checker**.

## The problem, and what is different

Uploading lecture PDFs to a generic chat assistant gives fluent answers with no guarantee that a claim is actually in the notes, and study schedules that never react to what you missed. Study Copilot adds two safeguards:

- **Verified citations.** Every answer, quiz question, summary, and grade must include a `doc_id`, page number, and verbatim quote that exists on that page. The Verifier checks quotes deterministically before any LLM judge runs. When verification fails, answers are withheld, quiz questions are dropped, unverified summaries are hidden, and grades are not saved. One repair attempt is allowed (`VERIFY_MAX_ATTEMPTS=2`).
- **A plan that adapts to your material and quiz mistakes.** Uploading a PDF derives topics from its headings (or one validated LLM topic call when headings are insufficient, including several topics for long lectures) and rebuilds the plan. Graded answers update topic mastery in SQLite, and the deterministic Planner writes a new plan version with a diff and a plain-English reason explaining which topics gained or lost minutes after the quiz or upload.

## Architecture

```mermaid
graph TD
    UI["Static three-pane UI (HTML/CSS/JS)"] --> API["FastAPI app/main.py"]
    API --> ORCH["Orchestrator: app/services.py"]
    ORCH --> RET["Retrieval agent"]
    ORCH --> QZ["Quiz agent"]
    ORCH --> VER["Verifier agent"]
    ORCH --> PLN["Planner agent"]
    RET --> DB[("SQLite WAL + FTS5 index")]
    QZ --> LLM["LLM gateway: Groq / Gemini / Fake"]
    VER --> LLM
    QZ --> DB
    VER --> DB
    PLN --> DB
    DB --> SEED["Shared read-only demo course seed"]

    classDef Primary fill:#00ffff,color:#000,stroke:#080d1a
    classDef Gateway fill:#ee82ff,color:#fff,stroke:#080d1a
    classDef DataLayer fill:#ff1493,color:#fff,stroke:#080d1a
    classDef External fill:#444,color:#ccc,stroke:#666

    subgraph Legend["Legend"]
        direction LR
        L1["Primary = agents"]:::Primary
        L2["Gateway = API / LLM"]:::Gateway
        L3["DataLayer = SQLite / seed"]:::DataLayer
        L4["External = browser"]:::External
    end

    class ORCH,RET,QZ,VER,PLN Primary
    class API,LLM Gateway
    class DB,SEED DataLayer
    class UI External
    style Legend fill:#080d1a,color:#00ffff,stroke:#00ffff
```

| Agent | What it does |
|---|---|
| **Retrieval** (`app/agents/retrieval.py`) | FTS5 BM25 keyword search over page-aware chunks with a LIKE fallback, course isolation, and untrusted-source wrapping. No embeddings API. |
| **Quiz** (`app/agents/quiz.py`) | Drafts and repairs grounded quiz questions with rubrics and citations; grades and repairs student answers using Pydantic-validated JSON output. |
| **Verifier** (`app/agents/verifier.py`) | Normalized verbatim quote-on-page check and rubric arithmetic first, then a fresh-context LLM judge. Skips the LLM when deterministic checks fail. Also verifies the course summary and fact-checker probe. |
| **Planner** (`app/agents/planner.py`) | Pure Python mastery-weighted, largest-remainder allocation over up to 14 days, deterministic plan diff, "why it changed" text, and transactional replan. No LLM calls. |
| **Orchestrator** (`app/services.py`) | Anonymous workspace cookie, active course selection, explicit demo activation (never auto-loads), PDF uploads with derived topics, background run execution with live trace updates, run and trace persistence, rate limits, document-signature-aware demo cache shared across demo workspaces, and friendly quota/error mapping. |
| **Study guide export** (`app/export.py`) | Deterministic reportlab PDF from stored verified summary, checked quotes, topic-matched source excerpts, mastery, plan, sources, and practice questions. No LLM calls. |

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # set GROQ_API_KEY (or GEMINI_API_KEY with LLM_PROVIDER=gemini)
.venv/bin/python scripts/build_demo_course.py
env -u PYTHONPATH .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`; health check at `/healthz`. The app loads `.env` automatically at startup without overriding existing environment variables. Unset `PYTHONPATH` locally so inherited ROS2 Jazzy paths do not load `launch_testing` pytest plugins.

### Environment variables

See `.env.example` for the full list. Main ones: `LLM_PROVIDER` (`groq`, `gemini`, or `fake`), `GROQ_API_KEY`, `GROQ_MODEL` (`openai/gpt-oss-120b`), `GEMINI_API_KEY`, `VERIFY_MAX_ATTEMPTS=2`, `DEMO_DAYS_UNTIL_EXAM=10`, `COOKIE_SECURE=false` (set `true` on Render), `TRUST_PROXY=true`, `DATA_DIR`, `SEED_DIR`.

### Tests

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q
.venv/bin/ruff check .
node --check app/static/app.js
.venv/bin/python scripts/build_demo_course.py
```

CI (`.github/workflows/ci.yml`) runs `ruff check .` and `python -m pytest -q` on Python 3.12.

## Screenshots from the live app

![Fact-checker rejecting a deliberately false claim with a real quote](docs/fact-checker-rejection.png)

![Study plan version change after a wrong quiz answer, showing signed minute deltas and mastery](docs/plan-change.png)

## Evidence (measured)

Measured results only; each item is reproducible with the commands above unless marked live.

- **Automated suite:** `69 passed` with `pytest -q` (local, Python 3.12) and `ruff check .` clean; `node --check app/static/app.js` clean.
- **Adversarial tests now covered:** hidden prompt-injection instructions inside a PDF stay escaped and cannot pass a fabricated citation; invalid rubric totals (zero, negative, empty, duplicate criteria) are rejected deterministically; uploading invalidates cached demo results; an unverified summary is stored as unverified and never returned by `/api/state`; read-only endpoints do not mint a workspace cookie; async runs stream live trace events and persist failures for polling; a second workspace reuses the cached demo probe result with no LLM calls; study-guide PDFs contain verified material and reject empty courses; invalid exam dates return HTTP 400; uploads fall back to a verified extractive summary when the overview call is unavailable.
- **Local headless browser verification (Playwright, deterministic fake provider):** empty start with `Upload your PDF` and `Try the demo course` buttons (no auto-load), upload from empty creates a new course with real section-heading examples (no filename fallback), create course then upload, stale workspace cookie recovery after data reset, demo activation via explicit demo button, fact-checker auto-switches to demo, one pink primary action button, "How this was checked" first card in Study tools, single study guide download link, `Press Start 2P` exactly once in CSS, no `innerHTML`, no `border: 2px`, no `win-controls`. All checks pass with no console or page errors at desktop (1366x768) and mobile (390x844).
- **Live notebook-studio E2E on deployed `main` (Dec 25, 2026, real Groq, fresh browser context):** page loaded in 2.0 s (warm); async fact-checker probe finished in 1.3 s with `REJECTED` and `check_citation` + `integrity_probe` in the trace; a second probe returned from cache in 0.1 s; created course `Cell Biology 101`, uploaded `cell_notes.pdf` in 1.1 s (1 overview call, verified summary), downloaded `study-guide-cell-biology-101.pdf` (4027 bytes); asked a suggested question in 1.3 s (verified cited answer); generated a 2-question quiz in 1.8 s; graded an answer in 2.3 s with `GRADE VERIFIED` and the scope note. Estimated **8 LLM requests** (1 probe + 1 upload + 2 ask + 2 quiz + 2 grade), no console errors. A follow-up check confirmed the demo study-guide PDF (5174 bytes) and trace status `Checked · 2 steps · 1 rejected`.
- **Live final real-Groq non-CS nutrition PDF E2E (Dec 25, 2026, deployed `main`):** created a user course, uploaded `nutrition_basics.pdf` (1 LLM overview call; summary verified; topics `Macronutrients`, `Micronutrients` from headings), asked `Explain Macronutrients in your own words.` and got a verified cited answer after one repair, generated a 2-question quiz, submitted a deliberately wrong answer and got `0 / 2`, `GRADE VERIFIED`, what-was-missing and where-to-read, and plan v2 with `Macronutrients +40 min`, `Micronutrients −40 min`, ran the fact-checker probe (`unsupported`, `REJECTED`), and confirmed an invalid `.txt` upload returns HTTP 400 with "File does not start with %PDF magic bytes." No demo content appeared in the user course. Estimated LLM requests for the run: **10** (1 overview + 4 ask + 2 quiz + 2 grade + 1 probe), under the 15-request verification cap.
- **Live trace timings from that run (warm instance):** Ask `fts5_search` 1 ms, `draft_answer` 585 ms, `verify_answer` **rejected** 723 ms, `repair_answer` 814 ms, `verify_answer` ok 499 ms (4.0 s total); Quiz `draft_questions` 1125 ms, `verify_questions` 615 ms (3.1 s); Grade `grade_answer` 812 ms, `verify_grade` 346 ms (2.6 s); probe `integrity_probe` rejected 471 ms (1.8 s). The live Ask run genuinely exercised the reject-then-repair path.
- **Live cold start (Dec 24, 2026, fresh browser context):** first page load completed in **17.7 s** after Render woke from sleep (two transient 503/405 responses while waking, then 200); the fact-checker probe returned HTTP 200 with verdict `unsupported`. Cold starts and free-tier queueing are much slower than the warm timings above; see Error handling and latency.

## Error handling and latency

- **Provider failures** (`LLMTimeout`, `LLMRateLimited`, `LLMUnavailable`, `LLMInvalidOutput`) retry with bounded exponential backoff and map to HTTP 504, 429 (with `Retry-After`), 503, and 502 with clear messages. When the free quota runs out, `QUOTA_EXCEEDED` is shown and cached demo results remain available.
- **Upload validation**: 10 MB and 100 page limits, `%PDF` magic bytes, encryption, page count, and a 50-character minimum of extractable text; at most 5 documents per course.
- **Why some answers take over 25 s:** answers run two sequential model calls (draft + independent judge), grades and quiz generation run similar verification chains, and the free tier can queue requests or answer 429s with a `Retry-After` delay before bounded retries. A fresh Render instance also has to spin up. Verification is not removed to hide this. Instead, ask/quiz/grade/plan/probe run in the background (`?async=1`) so the UI polls the run, shows live trace steps and elapsed time while waiting, and records per-handoff latency. A request that times out after retries returns a clear 504 instead of an unverified answer.
- **Groq free-tier limits:** for `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, and `qwen/qwen3.8-27b`, the [official rate-limits page](https://console.groq.com/docs/rate-limits) lists **10 RPM, 100 RPD, 8K TPM, 200K TPD**. An uncached full demo flow uses roughly 7 LLM requests and 13K tokens, so expect about **12–14 full demo runs per day**; repeated demo answers, quizzes, and the deterministic probe are cached across demo workspaces and keyed by the course's document signature so they do not call the LLM.

## Known limitations

- **Render free tier uses ephemeral disk**: uploaded PDFs, workspace state, and the SQLite database are wiped on restart or redeploy. The preloaded demo course is restored from `seed/demo_course.json` at startup.
- **Keyword retrieval only**: FTS5 BM25 matches keywords; there is no semantic or embedding-based search, so a question must share useful terms with the notes (or be rephrased).
- **Anonymous workspaces**: an HttpOnly cookie isolates each browser workspace, with per-workspace and per-IP rate limits. There are no accounts, payments, or long-term storage. Do not upload confidential documents to the public deployment.
- **Fact-checker needs the LLM judge**: the deliberate false claim passes the deterministic quote check by design, so on a cold or quota-exhausted instance the probe needs a live model call or shows a clear error.
- **PDFs only, text-based**: scanned images without an extractable text layer are rejected rather than OCR'd.

## Third-party libraries and models

| Dependency | Version | Role |
|---|---|---|
| fastapi | 0.168.4 | HTTP API and static assets |
| uvicorn | 0.58.0 | ASGI server |
| httpx | 0.29.0 | Direct REST calls to LLM providers |
| pydantic | 2.14.4 | Validated structured outputs |
| pypdf | 7.4.2 | PDF text extraction |
| python-multipart | 0.0.37 | Multipart PDF uploads |
| reportlab | unpinned | Demo course PDF generation and study-guide PDF export |
| pytest, ruff | dev | Tests and linting |

**Models (remote APIs only, no local weights):** Groq `openai/gpt-oss-120b` by default (strict JSON schema outputs), Gemini `gemini-3.5-flash-lite` as an env-switchable alternative, and a `fake` provider for offline deterministic tests. No embeddings model or vector database is used.

All application code, prompts, and the four CS 210 demo lectures are original work, released under the [MIT License](LICENSE).
