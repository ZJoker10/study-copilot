# Study Copilot

**Evidence-Gated AI Study Assistant.** A multi-agent exam-prep app that answers questions from your PDFs only after verifying cited quotes, generates graded quizzes, and adapts your study plan to what you got wrong.

**[Try the live app → https://study-copilot-xd5s.onrender.com/](https://study-copilot-xd5s.onrender.com/)** · **[Watch the 2:14 demo → https://youtu.be/UOUmSUlr9lo](https://youtu.be/UOUmSUlr9lo)** · **[Source on GitHub →](https://github.com/ZJoker10/study-copilot)**

On Render's free tier the service spins down after inactivity, so the first load (and the first fact-checker run) can take about a minute. Answers and quiz generation can take from tens of seconds to over a minute when the free-tier model queue is busy, and consecutive model calls can wait through 429 retries on the free token-per-minute budget; each action shows live progress and the trace updates while it runs.

> **Competition branch note (2026-12-26):** code commit `381c800` is pushed fast-forward to both `origin/competition/zyrelyx` and `origin/main` (after `508bed2` output-token/error-classification and `49da1d5` per-draft quiz repair), with documentation commits on top. GitHub Actions for `381c800` passed. Live Render deployment was verified at 00:22:11 UTC (`build: 381c800fd...`) and the docs commit serving at 00:35:37 UTC reported `build: 373a050a...` with application/test code identical to `381c800`. A **fresh incognito live-LLM E2E passed on that deployed build at 00:36–00:38 UTC**: fact-checker **REJECTED**, grounded answer **VERIFIED** with highlighted citation, 2-question quiz checked, deliberately wrong answer graded **0 / 6 · GRADE VERIFIED** after one rejected-and-repaired draft, plan v2, study-guide PDF, reset; zero console/page/network/HTTP errors. **Actual live model observed in the trace: `openai/gpt-oss-20b`** (manifest `render.yaml` still declares `120b`; Render env not inspected). The final 2:13.6 live walkthrough is public on YouTube at **https://youtu.be/UOUmSUlr9lo** (verified public/playable when checked logged out on 2026-12-26 11:35–11:41 UTC). The prepared organizer eligibility email draft (`docs/ORGANIZER_EMAIL_DRAFT.eml`) remains **unsent** in this environment, and no organizer reply is stored in the repository; the entrant reports eligibility is resolved. See [live E2E report](docs/LIVE_E2E_2026-12-26.md), [overnight final audit](docs/OVERNIGHT_FINAL_AUDIT.md), [submission checklist](docs/SUBMISSION_CHECKLIST.md), and historical [final submission audit](docs/FINAL_SUBMISSION_AUDIT.md).

## Competition package (Zyrelyx Global AI Hackathon)

| Document | What it covers |
|---|---|
| [docs/COMPETITION_REQUIREMENTS.md](docs/COMPETITION_REQUIREMENTS.md) | Official rules/schedule/judging sources, requirement-by-requirement status, Git-history/build-window analysis, and questions for the organizer |
| [docs/COMPETITION_AUDIT.md](docs/COMPETITION_AUDIT.md) | Blunt baseline audit mapped to the rubric and the phased improvement plan |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Detailed architecture, Mermaid diagrams, verification flow, data model, orchestration, security, and scaling limits |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Offline deterministic evaluation methodology and results (labeled synthetic; not live-model accuracy) |
| [docs/COMPETITION_PITCH.md](docs/COMPETITION_PITCH.md) | Problem, differentiator, rubric alignment, measured evidence, honest limits, and production path |
| [docs/COMPETITION_DEMO_SCRIPT.md](docs/COMPETITION_DEMO_SCRIPT.md) | Final 3-minute walkthrough script with prep, spoken lines, expected screen states, and fallbacks |
| [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md) | Deliverable status, verification gate results, entrant/eligibility actions, attribution, Devpost fields, and pending approvals |
| [docs/LIVE_E2E_2026-12-26.md](docs/LIVE_E2E_2026-12-26.md) | Fresh incognito live-LLM E2E on the deployed build (`373a050`, code `381c800`): timings, observed model `openai/gpt-oss-20b`, zero browser/network errors, final walkthrough video specs, and raw evidence links |
| [docs/OVERNIGHT_FINAL_AUDIT.md](docs/OVERNIGHT_FINAL_AUDIT.md) | **Authoritative 2026-12-26 final audit** of `381c800`: verdict/score, Git/release state, implemented fixes, local/Fake-provider/live test evidence, remaining issues, recording status, submission readiness, and limitations |
| [docs/FINAL_SUBMISSION_AUDIT.md](docs/FINAL_SUBMISSION_AUDIT.md) | Earlier 2026-12-26 consolidated audit (superseded by the overnight final audit): workflow report, risk register, live-quiz diagnosis, eligibility checklist, and historical CONDITIONAL GO rationale |

Older planning notes (`docs/WRITEUP.md`, `docs/SUBMISSION.md`, `docs/DEMO_SCRIPT.md`, `docs/VIDEO_REHEARSAL.md`) are retained as historical archives; the table above is authoritative for the competition submission.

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

- **Verified citations.** Every answer, quiz question, summary, and grade must include a `doc_id`, page number, and verbatim quote that exists on that page. The Verifier checks quotes deterministically before any LLM judge runs. When verification fails, answers are withheld, quiz questions are dropped, unverified summaries are hidden, and grades are not saved. Answers and grades get at most one repair attempt (`VERIFY_MAX_ATTEMPTS=2`); each rejected quiz draft gets its own single bounded repair. Course summaries are checked deterministically for quote presence, length, and course scope only (no LLM judge and no repair), so "checked" for a summary means verbatim quote presence, not semantic entailment.
- **A plan that adapts to your material and quiz mistakes.** Uploading a PDF derives topics from its headings (or one validated LLM topic call when headings are insufficient, including several topics for long lectures) and rebuilds the plan. Graded answers update topic mastery in SQLite, and the deterministic Planner writes a new plan version with a diff and a plain-English reason explaining which topics gained or lost minutes after the quiz or upload.

## Architecture

The detailed architecture, trust pipeline, data model, and scaling limits are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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
| **Quiz** (`app/agents/quiz.py`) | Drafts grounded quiz questions with rubrics and citations using the configured output-token budget; repairs each rejected draft once; grades and repairs student answers using Pydantic-validated JSON output. |
| **Verifier** (`app/agents/verifier.py`) | Normalized verbatim quote-on-page and claim-citation checks, course-scoped citations, and rubric arithmetic first, then a fresh-context LLM judge. Skips the LLM when deterministic checks fail. Returns claim/rubric/arithmetic evidence for traces and persists accepted grade verification. Checks course summaries deterministically (quote presence/length/scope only) and judges the fact-checker probe. |
| **Planner** (`app/agents/planner.py`) | Pure Python mastery-weighted, largest-remainder allocation over 1–14 days; every day sums to exactly 60 minutes with a 5-minute topic floor when it fits, deterministic plan diff, "why it changed" text, and transactional replan. No LLM calls. |
| **Orchestrator** (`app/services.py`) | Anonymous workspace cookie, active course selection, explicit demo activation (never auto-loads), PDF uploads with derived topics, background run execution with live trace updates, structured persistent trace events, run wall-clock deadline, bounded LRU demo cache shared across demo workspaces, rate limits, and friendly quota/error mapping. |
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

See `.env.example` for the full list. Main ones: `LLM_PROVIDER` (`groq`, `gemini`, or `fake`), `GROQ_API_KEY`, `GROQ_MODEL` (`openai/gpt-oss-120b` default in code/`render.yaml`), `GROQ_FALLBACK_MODEL` (`openai/gpt-oss-20b`), `GEMINI_API_KEY`, `LLM_MAX_OUTPUT_TOKENS=4096` (used by all structured calls), `VERIFY_MAX_ATTEMPTS=2`, `RUN_DEADLINE_S=120`, `MAX_UPLOAD_BYTES=52428800`, `DEMO_CACHE_MAX_ENTRIES=128`, `DEMO_DAYS_UNTIL_EXAM=10`, `COOKIE_SECURE=false` (set `true` on Render), `TRUST_PROXY=true`, `ALLOWED_ORIGINS=` (optional comma-separated extra origins for mutating requests), `DATA_DIR`, `SEED_DIR`.

### Tests and evaluation

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q
env -u PYTHONPATH .venv/bin/ruff check .
node --check app/static/app.js
env -u PYTHONPATH .venv/bin/python scripts/build_demo_course.py

# Deterministic offline evaluation (synthetic FakeLLMProvider guardrail checks)
env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation \
  --json-out tests/evaluation/latest_report.json \
  --markdown-out tests/evaluation/latest_report.md
env -u PYTHONPATH .venv/bin/python -m pytest tests/evaluation -q
```

CI (`.github/workflows/ci.yml`) runs `ruff check .` and `python -m pytest -q` on Python 3.12 (the evaluation wrapper is part of pytest). The normal suite covers contracts, migrations, FTS retrieval, verifier gates, planner budgets, API workflows, uploads, provider fallback and output-budget/error classification, per-draft quiz repair, async runs, UI constraints, security headers/Origin checks, run deadlines, demo-cache bounds, grade traceability, and the evaluation suite.

## Screenshots from the live app

![Fact-checker rejecting a deliberately false claim with a real quote](docs/fact-checker-rejection.png)

![Study plan version change after a wrong quiz answer, showing signed minute deltas and mastery](docs/plan-change.png)

## Evidence (measured)

Measured results only; each item is reproducible with the commands above unless marked live. Observations labeled `main` @ `8a92a46` and `a7adb01` are historical; the live URL reported `381c800` via `/health` at 00:22 UTC and docs build `373a050` (app/test code = `381c800`) at 00:35 UTC, and the live E2E ran on that deployment. Synthetic evaluation, Fake-provider tests, and live-model observations are kept separate.

- **Automated suite (local `competition/zyrelyx` @ `381c800`):** `98 passed` with `env -u PYTHONPATH .venv/bin/python -m pytest -o addopts="" -p no:cacheprovider -q` (Python 3.12; one upstream Starlette deprecation warning), `ruff check --no-cache .` clean, `node --check app/static/app.js` clean.
- **Deterministic evaluation suite (offline, synthetic):** **36 / 36 checks across 8 scenarios** with byte-identical JSON/Markdown reports; these measure guardrail/workflow invariants with `FakeLLMProvider` against real service/database/planner code, not live-model accuracy. See [docs/EVALUATION.md](docs/EVALUATION.md) and `tests/evaluation/latest_report.md`.
- **Local browser smoke on `competition/zyrelyx` (Playwright headless Chromium, local fake provider, desktop 1440×1000 + mobile 390×844):** empty-first start (`Upload your PDF` / `Try the demo course`, 0 docs, 0 example buttons), demo activation (4 docs, CS 210 title, 3 suggested questions), fact-checker **REJECTED** (`unsupported`) with trace auto-expanded and `check_citation` + `integrity_probe`, grounded Ask with cited answer, 2-question quiz + wrong-answer grade **GRADE VERIFIED** + plan v2 + trace `verify_grade`/`replan`, **Reset workspace** returning to empty, mobile tabs and Study tools pane. No console/page/network errors. Local fake-provider smoke, not the live deployment.
- **Real-lecture-PDF browser E2E on `381c800` (Playwright headless Chromium, local source-driven fake provider, desktop 1440×1000 + mobile 390×844, Dec 26, 2026):** uploaded the real `L07_linear_classifiers.pdf` (2 pages) through the UI and got a verified course summary labelled `Cited quotes checked verbatim`; asked a question with citation `[1] L07_linear_classifiers.pdf, p. 1` and a highlighted verbatim source mark; a repeated question on the uploaded course ran fresh (not a demo cache hit); generated a 2-question quiz, graded both answers with `GRADE VERIFIED` and plan v2, finished at `6 / 6`; reloaded and restored the persisted quiz; uploaded a second real lecture (`L12_ann.pdf`); verified mobile tabs and Study tools; and on a separate demo workspace verified the second identical ask is labelled `Checked · cached demo result (no fresh model or verifier call)` with `Cached demo answer reused`. No console/page/network errors. Local Fake-provider evidence, not live Groq.
- **Live deployment verification on `381c800` (Dec 26, 2026, 00:22 UTC, read-only):** `/health` and `/healthz` returned HTTP 200 with `build: 381c800fd2370552d4507a07accc615645ff89fa`; `/` returned HTTP 200; `/static/app.js` contained `Cited quotes checked verbatim` and `cached demo result`; a fresh cookie `/api/state` returned `empty: true` with `max_upload_bytes: 52428800`.
- **Fresh incognito live-LLM E2E on deployed build `373a050` (app/test code = `381c800`), Dec 26, 2026, 00:36–00:38 UTC, real Groq:** Playwright Chromium fresh context with `/api/reset` clearing the process-wide demo cache before loading; no interception or staging. Empty-first (0 docs, 0 example buttons) → demo course (4 PDFs, `Cited quotes checked verbatim`) → fact-checker **REJECTED** in 1.425 s (`Checked · 5 steps · 1 rejected`) with source highlight `Lecture 4, p. 4 of 4` → grounded ask **VERIFIED** in 1.910 s (`Checked · 6 steps · all checks passed`, citations `[1] Lecture 4, p. 4` and `[2] Lecture 4, p. 3`) with highlighted source page → 2-question quiz drafted and checked in 12.408 s (`Question 1 of 2`) → deliberately wrong answer graded **0 / 6**, **GRADE VERIFIED** with the scope note in 18.687 s (`Checked · 8 steps · 1 rejected and repaired`), after a real ~62 s free-tier token-window countdown → plan **v2** with signed minute deltas → study-guide PDF downloaded (6,708 bytes) → reset to empty-first. **Actual live model observed in the trace: `openai/gpt-oss-20b`.** Zero console errors, page errors, failed requests, or HTTP ≥400 responses. Raw log: `docs/evidence/live_walkthrough_2026-12-26.json`; report: [docs/LIVE_E2E_2026-12-26.md](docs/LIVE_E2E_2026-12-26.md). This is a small-sample demo-course live check, not a benchmark.
- **Final live walkthrough video (public on YouTube):** https://youtu.be/UOUmSUlr9lo — verified public/playable when checked logged out on 2026-12-26 11:35–11:41 UTC (watch page `playabilityStatus: OK`, `isPrivate: false`, `isUnlisted: false`, `playableInEmbed: true`, `oEmbed` HTTP 200, title `Study Copilot — Evidence-Gated AI Study Assistant | Live Hackathon Demo`, channel `Zeyad Kandil`, 134 s reported duration). Local source recording: H.264 (`yuv420p`), 1440×1000, 25 fps, AAC 48 kHz mono narration, **133.6 s (2:13.6)**, ~7.7 MB, `+faststart`. Unedited real-time capture of the live session above plus a 5 s evidence closing card; persistent banner labels URL, fresh incognito, build `373a050`, and observed model `openai/gpt-oss-20b`; voiceover (edge-tts `en-US-AriaNeural`) narrates only visible actions. A separate labeled local Fake-provider preview also exists.
- **Local curl checks on `competition/zyrelyx` (uvicorn + fake provider):** `/health` returns 200 with CSP and security headers; cross-origin `POST /api/ask` (`Origin: https://evil.example`) returns 403 `BAD_ORIGIN`; fresh `/api/state` is `empty: true`; explicit demo activation yields 4 documents, 4 topics, plan version 1; cross-origin `/api/reset` returns 403 and leaves the demo intact.
- **Hardening and adversarial coverage:** security headers/CSP (including relaxed `/docs` CSP), Origin allow/deny (evil, `null`, same-origin, `ALLOWED_ORIGINS`, proxy headers, no cookie on rejection), sync/async `RUN_DEADLINE_S=0.0` fail-closed 504 persisted as a failed run, bounded LRU demo cache, grade verification details returned/traced/persisted, judge-rejected grade withheld without saving or plan mutation, legacy `answers` table migration adds `verification_json`; hidden prompt-injection instructions inside a PDF stay escaped and cannot pass a fabricated citation; invalid rubric totals (zero, negative, empty, duplicate criteria) are rejected deterministically; uploading invalidates cached demo results; an unverified summary is stored as unverified and never returned by `/api/state`; read-only endpoints do not mint a workspace cookie; async runs stream live trace events and persist failures for polling; a second workspace reuses the cached demo probe result with no LLM calls; study-guide PDFs contain verified material and reject empty courses; invalid exam dates return HTTP 400; uploads fall back to a verified extractive summary when the overview call is unavailable; repaired quiz drafts pass the full batch judge before inclusion; grade + mastery + replan + saved result commit in one `BEGIN IMMEDIATE` transaction with rollback on failure and optional `submission_id`/`Idempotency-Key` replay (`duplicate: true`, no new model call); unexpected exceptions are logged server-side while API/run records return only `An internal error occurred.`; `/health` exposes a sanitized `build` identifier from environment commit variables.
- **Live notebook-studio E2E on deployed `main` @ `8a92a46` (Dec 25, 2026, real Groq, fresh browser context):** page loaded in 2.0 s (warm); async fact-checker probe finished in 1.3 s with `REJECTED` and `check_citation` + `integrity_probe` in the trace; a second probe returned from cache in 0.1 s; created course `Cell Biology 101`, uploaded `cell_notes.pdf` in 1.1 s (1 overview call, verified summary), downloaded `study-guide-cell-biology-101.pdf` (4027 bytes); asked a suggested question in 1.3 s (verified cited answer); generated a 2-question quiz in 1.8 s; graded an answer in 2.3 s with `GRADE VERIFIED` and the scope note. Estimated **8 LLM requests** (1 probe + 1 upload + 2 ask + 2 quiz + 2 grade), no console errors. A follow-up check confirmed the demo study-guide PDF (5174 bytes) and trace status `Checked · 2 steps · 1 rejected`.
- **Live final real-Groq non-CS nutrition PDF E2E (Dec 25, 2026, deployed `main` @ `8a92a46`):** created a user course, uploaded `nutrition_basics.pdf` (1 LLM overview call; summary verified; topics `Macronutrients`, `Micronutrients` from headings), asked `Explain Macronutrients in your own words.` and got a verified cited answer after one repair, generated a 2-question quiz, submitted a deliberately wrong answer and got `0 / 2`, `GRADE VERIFIED`, what-was-missing and where-to-read, and plan v2 with `Macronutrients +40 min`, `Micronutrients −40 min`, ran the fact-checker probe (`unsupported`, `REJECTED`), and confirmed an invalid `.txt` upload returns HTTP 400 with "File does not start with %PDF magic bytes." No demo content appeared in the user course. Estimated LLM requests for the run: **10** (1 overview + 4 ask + 2 quiz + 2 grade + 1 probe), under the 15-request verification cap.
- **Live trace timings from that run (warm instance):** Ask `fts5_search` 1 ms, `draft_answer` 585 ms, `verify_answer` **rejected** 723 ms, `repair_answer` 814 ms, `verify_answer` ok 499 ms (4.0 s total); Quiz `draft_questions` 1125 ms, `verify_questions` 615 ms (3.1 s); Grade `grade_answer` 812 ms, `verify_grade` 346 ms (2.6 s); probe `integrity_probe` rejected 471 ms (1.8 s). The live Ask run genuinely exercised the reject-then-repair path.
- **Live cold start (Dec 24, 2026, fresh browser context):** first page load completed in **17.7 s** after Render woke from sleep (two transient 503/405 responses while waking, then 200); the fact-checker probe returned HTTP 200 with verdict `unsupported`. Cold starts and free-tier queueing are much slower than the warm timings above; see Error handling and latency.
- **Live deployment model observation (Dec 25–26, 2026, deployed `a7adb01` and `373a050`):** fresh live traces reported **`openai/gpt-oss-20b`** as the actual model used (earlier probe/ask `primary_model` with `fallback_used: false`; 00:36–00:38 UTC E2E `model_used` event and run trace show `openai/gpt-oss-20b`). `render.yaml` still declares `GROQ_MODEL=openai/gpt-oss-120b`; the Render dashboard environment was not inspected, so the cause of the difference is not asserted. Disclose the observed live model `openai/gpt-oss-20b`. This is a live observation, not a synthetic evaluation result.
- **Historical local real-Groq reproduction on `49da1d5` (`GROQ_MODEL=openai/gpt-oss-20b`, Dec 26, 2026; local `.tmp/` scripts, not live Render; separate from the deployed E2E above):**
  - `count=2` quiz succeeded in **3.2 s** with **2 verified questions** (draft 2.40 s / 3,290 tokens; batch judge 0.73 s / 2,821 tokens).
  - `count=4` quiz succeeded in **61.9 s** with **2 verified questions** out of 4 requested: 2 drafts failed deterministic quote checks and were each repaired once; after repair one was rejected by the judge on claim-support grounds and the other survived; 6 total model requests waited through multiple 429s (`Retry-After` 2–19 s). The run returned the verified survivors rather than withholding the whole quiz.
  - Quiz `count=2` → grade `"I don't know."` → plan succeeded end-to-end in **~43 s** due to repeated 429 waits: attempt 1 was rejected deterministically for missing citations, the repair added a verbatim citation, the judge supported the grade, the grade saved `0/7` with `GRADE VERIFIED`, and the plan moved to version 2.
  - Probe + ask on a fresh demo succeeded in **4.46 s** total with one 429: probe verdict `unsupported`; ask was answerable, verified, and cited.
  - Observation: Groq free-tier `openai/gpt-oss-20b` reported **8,000 tokens/minute** and **100 requests/day** in response headers; multi-call workflows can wait through 429 retries and can still end in `QUOTA_EXCEEDED` if retries are exhausted. These are small-sample local observations, not a benchmark.

## Error handling and latency

- **Provider failures** (`LLMTimeout`, `LLMRateLimited`, `LLMUnavailable`, `LLMInvalidOutput`) retry with bounded exponential backoff and map to HTTP 504, 429 (with `Retry-After`), 503, and 502 with clear messages. Groq HTTP 400 with `json_validate_failed` (for example, truncated reasoning-model JSON) maps to `LLMInvalidOutput` without retrying; all structured calls use `LLM_MAX_OUTPUT_TOKENS` (default 4096) so output is not truncated by tight per-call caps. When the free quota runs out, `QUOTA_EXCEEDED` is shown and cached demo results remain available.
- **Upload validation**: 50 MB (configurable via `MAX_UPLOAD_BYTES`) and 100 page limits, `%PDF` magic bytes, encryption, page count, and a 50-character minimum of extractable text; at most 5 documents per course. The UI reads the active limit from `/api/state`.
- **Why some answers take over 25 s:** answers run two sequential model calls (draft + independent judge), grades and quiz generation run similar verification chains, and the free tier can queue requests or answer 429s with a `Retry-After` delay before bounded retries. A fresh Render instance also has to spin up. Verification is not removed to hide this. Instead, ask/quiz/grade/plan/probe run in the background (`?async=1`) so the UI polls the run, shows live trace steps and elapsed time while waiting, and records per-handoff latency. A request that times out after retries returns a clear 504 instead of an unverified answer.
- **Hardening on `competition/zyrelyx`:** mutating browser requests must be same-origin (or listed in `ALLOWED_ORIGINS`), with `Origin: null` rejected and non-browser clients without `Origin` allowed; the boundary sends CSP and related security headers (product page allows only self + Google Fonts scripts/styles; Swagger/ReDoc get a relaxed CSP); each run has a wall-clock `RUN_DEADLINE_S` (default 120 s) that fails closed with HTTP 504 `RUN_DEADLINE` and persists the failed run; the shared demo cache is an `OrderedDict` LRU bounded by `DEMO_CACHE_MAX_ENTRIES` (default 128); accepted grades persist `verification_json`, while rejected grades are withheld without changing mastery or plan.
- **Groq free-tier limits:** for `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, and `qwen/qwen3.8-27b`, the [official rate-limits page](https://console.groq.com/docs/rate-limits) lists **10 RPM, 100 RPD, 8K TPM, 200K TPD**; response headers observed with `openai/gpt-oss-20b` on 2026-12-26 confirmed 100 requests/day and 8,000 tokens/minute. Even a single uncached multi-call workflow can cross the 8K TPM window and wait through several 429s (observed `Retry-After` up to 19 s; 61.9 s for a 4-question quiz, 43.0 s for a grade), and exhausted retries surface as `QUOTA_EXCEEDED`. Repeated demo answers and the deterministic probe are cached across demo workspaces and keyed by the course's document signature so they do not call the LLM (quizzes are not shared-cached because each quiz persists workspace-owned question IDs and `focus_weak` depends on per-workspace mastery). On the competition branch the cache is bounded to `DEMO_CACHE_MAX_ENTRIES` entries and invalidated on upload/reset.

## Known limitations

- **Render free tier uses ephemeral disk**: uploaded PDFs, workspace state, and the SQLite database are wiped on restart or redeploy. The demo course is restored from `seed/demo_course.json` at startup but only appears in a workspace after explicit **Try the demo course** / **Test the fact-checker** activation.
- **Keyword retrieval only**: FTS5 BM25 matches keywords; there is no semantic or embedding-based search, so a question must share useful terms with the notes (or be rephrased). Scanned images without an extractable text layer are rejected rather than OCR'd.
- **Anonymous workspaces**: an HttpOnly cookie isolates each browser workspace, with per-workspace and per-IP rate limits. There are no accounts, payments, or long-term storage. Do not upload confidential documents to the public deployment. Resetting a workspace clears that workspace's courses/uploads/plans/runs; other workspaces are untouched.
- **Single-process prototype limits**: the run worker pool (`MAX_WORKERS=2`), rate-limit buckets, and demo cache are process-local; SQLite and uploads live on the local disk. Horizontal scaling would need shared persistence, a durable job queue/cache/rate limiter, and retention cleanup (no cleanup job exists yet).
- **Runs have a deadline, not cancellation**: `RUN_DEADLINE_S` fails a run closed, but there is no user-triggered cancel endpoint, and queued work can wait behind two workers.
- **Fact-checker needs the LLM judge**: the deliberate false claim passes the deterministic quote check by design, so on a cold or quota-exhausted instance the probe needs a live model call or shows a clear error rather than faking a rejection.
- **Grading scope**: deterministic checks plus a fresh-context judge verify rubric arithmetic, citations, and consistency; this is fail-closed reliability, not a guarantee of human-equivalent semantic grading.
- **Live verification scope and remaining gaps**: a fresh incognito live-LLM E2E passed on deployed build `373a050` (app/test code = `381c800`) with observed live model `openai/gpt-oss-20b` and zero browser/network errors, but it covered one 2-question quiz, one grade, one probe, and one ask on the demo course; uploaded-PDF flows on the deployed build were not re-run live (covered locally with the Fake provider), and the live check is not a benchmark. The deployed trace uses `openai/gpt-oss-20b` while `render.yaml` declares `openai/gpt-oss-120b`; Render env was not inspected. The final walkthrough is public on YouTube at https://youtu.be/UOUmSUlr9lo (verified public/playable logged out on 2026-12-26 11:35–11:41 UTC). The prepared organizer eligibility draft (`docs/ORGANIZER_EMAIL_DRAFT.eml`) remains unsent in this environment and no organizer reply is stored in the repository; the entrant reports eligibility is resolved. Competition-specific eligibility and build-window questions are tracked in [docs/COMPETITION_REQUIREMENTS.md](docs/COMPETITION_REQUIREMENTS.md), [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md), and [docs/OVERNIGHT_FINAL_AUDIT.md](docs/OVERNIGHT_FINAL_AUDIT.md).

## Third-party libraries and models

| Dependency | Version | Role |
|---|---|---|
| Python | 3.12 | Runtime |
| fastapi | 0.168.4 | HTTP API and static assets |
| uvicorn | 0.58.0 | ASGI server |
| httpx | 0.29.0 | Direct REST calls to LLM providers |
| pydantic | 2.14.4 | Validated structured outputs |
| pypdf | 7.4.2 | PDF text extraction |
| python-multipart | 0.0.37 | Multipart PDF uploads |
| reportlab | unpinned in requirements/pyproject | Demo course PDF generation and study-guide PDF export |
| SQLite + FTS5 | Python stdlib `sqlite3` | Persistence and keyword retrieval |
| pytest, ruff | dev | Tests and linting |
| Google Fonts | Nunito Sans, Space Mono, Press Start 2P | Frontend typography via `fonts.googleapis.com` / `fonts.gstatic.com` |
| Render | free web service (`render.yaml`) | Hosting |
| GitHub + GitHub Actions | `.github/workflows/ci.yml` | Source hosting and CI |

**Models (remote APIs only, no local weights):** Groq `openai/gpt-oss-120b` is declared by default in code/`render.yaml` (strict JSON schema outputs) with `openai/gpt-oss-20b` fallback on persistent 429; **live traces on the deployed service (2026-12-25–26, including the 00:36–00:38 UTC E2E) actually used `openai/gpt-oss-20b`**, so `openai/gpt-oss-20b` is the disclosed live model. Google Gemini `gemini-3.5-flash-lite` is an env-switchable alternative, and a `fake` provider is used for offline deterministic tests. No embeddings model or vector database is used in the retrieval path.

All application code, prompts, UI icons, and the four CS 210 demo lectures (Markdown sources and reportlab-generated PDFs in `seed/`) are original work, released under the [MIT License](LICENSE). Third-party components are credited in [docs/SUBMISSION_CHECKLIST.md §5](docs/SUBMISSION_CHECKLIST.md).
