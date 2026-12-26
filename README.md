# Study Copilot

**Evidence-Gated AI Study Assistant.**

A ForgeHacks December 2026 submission. Study Copilot turns lecture PDFs into cited answers, checked practice quizzes and grading, an adaptive study plan, and a printable study guide. Generated educational content must pass evidence checks before it is presented or saved.

**Live deployment:** https://study-copilot-xd5s.onrender.com/ (Render free tier; live Groq calls can hit `QUOTA_EXCEEDED` — see [docs/FORGEHACKS_DEPLOYMENT.md](docs/FORGEHACKS_DEPLOYMENT.md)). **Demo recording:** [docs/FORGEHACKS_DEMO_SCRIPT.md](docs/FORGEHACKS_DEMO_SCRIPT.md) describes the repeatable deterministic local demo and its disclosure.

- **Source-grounded answers with citations and quote highlighting.** Ask questions against your PDFs, then open numbered citations to the exact source page with the supporting sentence highlighted.
- **Evidence-verified quizzes and grading.** Questions carry rubrics and citations; grades show the score, a **GRADE VERIFIED** stamp, what was missed, and where to read. Rejected grades are not saved.
- **Adaptive study plans based on verified learning results.** Verified quiz results update topic mastery and create a new plan version with signed minute changes and plain-English reasons.

**Why the Evidence Gate is different.** Verification is a gate in the workflow, not a warning label. A draft must pass deterministic checks and, where applicable, a fresh-context LLM judge before it can be shown or saved. If it fails, it gets a bounded repair attempt; if it still fails, the answer is withheld, the quiz question is dropped, or the grade is refused. Every acceptance, rejection, repair, and withholding decision is recorded in a structured trace.

> **Free-tier rate-limit note:** Model calls can wait through free-tier rate-limit retries; the UI shows live progress and trace updates while work is in flight.

## Try the fact-checker in 60 seconds

Run the app locally first (see [Run locally](#run-locally)), then:

1. Open `http://localhost:8000`. The app starts on an empty screen with **Upload your PDF** and **Try the demo course**; the demo never auto-loads.
2. Click **Try the demo course** (or **Test the fact-checker**, which switches to the demo automatically). The **CS 210: Algorithms & Data Structures** demo course loads with four lecture PDFs.
3. In **Study tools**, click **Test the fact-checker**. It sends a deliberately false claim ("Dijkstra's algorithm remains correct on graphs with negative edge weights…") with a real quoted sentence from Lecture 4, page 4 through the same verification pipeline as a real answer.
4. The deterministic quote check passes because the quote is really on the page. The independent judge catches that the quote contradicts the claim, and the card shows **REJECTED** with the judge's issue. Click citation **[1]** to open the source page with the quoted sentence highlighted.
5. Under **How this was checked**, read the live status line and click **Show full timeline** to see the handoffs, statuses, and latencies.

No natural generation failure is staged: the contradiction is deliberate and the quote is real. On a user course, the fact-checker runs on the demo course and leaves the user's course untouched.

## Full study loop (about 3 minutes)

1. **Demo desk.** Left: **Sources** (course selector, PDFs, upload, create course, study-guide download). Middle: **Study chat** (checked course summary, numbered citations, suggested questions). Right: **Study tools** (**Study guide PDF**, **Quiz**, **Study plan**, **Test the fact-checker**, **How this was checked**). On narrow screens these become three tabs.
2. **Answers and citations.** Click a suggested question or ask your own, then submit **Ask my notes**. A verified answer appears with numbered citations and a **VERIFIED** stamp. Hover or tap a citation to preview the sentence; click it to open the page with the quote highlighted. If an answer draft fails verification twice, the answer is withheld with pages to read and rephrasing tips — unverified answer text is never shown.
3. **Quiz and grading.** In **Quiz**, choose 2 questions and click **Generate quiz**. Deliberately answer one wrong (for example, "Any weights work, including negative ones.") and submit. The score appears with a **GRADE VERIFIED** stamp and the note "This checks the grading, not whether your answer was right." You get feedback on **What was missing**, **Where to read**, and a **Next question** button. Rejected grades are not saved. At the end, a quiz summary shows the verified total, per-question review, and **Retake this quiz**.
4. **Adaptive plan.** The **Study plan** updates to a new version with plain-English reasons, signed minute changes under **What moved after the quiz**, topic mastery bars, and a day-by-day timeline.
5. **Study guide PDF.** Click **Download summary PDF** in **Study tools** (or **Download study guide PDF** in **Sources**) for a printable PDF with the verified summary, checked quotes, source excerpts, mastery, plan, sources, and practice questions with an answer key. It is built deterministically from stored verified data with no extra LLM calls.
6. **Your own PDF.** In **Sources**, create a course (title and optional exam date) and upload a text-based PDF (up to 50 MB, 100 pages, and 5 documents per course). Uploading from the empty screen or while the demo is active starts a course of your own and leaves the demo untouched; uploading while a user course is active adds to that course. The upload makes at most one LLM call for a verified summary and topics, and hides the summary if verification fails; if that call is unavailable, a deterministic extractive summary is verified and stored instead. Example chips come from that course's real section headings, with no extra LLM calls. Invalid files show a clear inline error. **Reset workspace** returns to the empty start screen and clears your uploads and courses; the demo course is not restored until you explicitly click **Try the demo course** or **Test the fact-checker**.

## How the Evidence Gate works

Answers, quiz questions, and grades go through the full gate. Course summaries and the fact-checker probe use the narrower paths noted below.

| Stage | What happens |
|---|---|
| **1. Draft** | Model output must match the expected Pydantic contract. Invalid structured output is treated as a typed provider failure and never shown as verified content. |
| **2. Deterministic checks** | The verifier checks normalized verbatim quote-on-page citations, active-course scope, claim-to-citation mapping, and grade rubric indices and arithmetic. If these fail, the LLM judge is skipped and the draft goes directly to bounded repair or fail-closed handling. |
| **3. Independent verification** | Where deterministic checks pass, a fresh-context LLM judge checks whether the cited source supports the answer claim, quiz question, or grade feedback. |
| **4. Bounded repair** | Answers and grades get at most one repair (`VERIFY_MAX_ATTEMPTS=2`, i.e. attempt 1 plus one repair). Each rejected quiz draft gets its own single repair and must pass the full gate again. There are no unbounded retry loops. |
| **5. Rejection or withholding** | Accepted output is shown or saved with verification evidence. Unsupported answers are withheld with pages to read; rejected quiz questions are dropped and a quiz is withheld if fewer than the minimum verified questions survive; rejected grades are not saved and do not change mastery or the plan. |
| **6. Traceable decisions** | Structured trace events record handoffs, statuses, attempts, issues, verification details, latency, and model metadata. Cached demo answers are labeled as cached with no fresh model or verifier call. |

**What the checks prove — and what they do not.** Deterministic checks prove that a quoted string exists on the cited page and belongs to the active course; they do not prove semantic entailment. Semantic support is the fresh-context LLM judge's job, and the judge is model-dependent: it can miss an unsupported claim or over-reject a valid repair. Grading is fail-closed for mechanical and judge-detected errors, not a guarantee of human-equivalent grading.

- **Course summaries** use deterministic quote, length, and course-scope checks only (no LLM judge and no repair). The UI labels them **"Cited quotes checked verbatim,"** not semantically verified.
- **The fact-checker probe** runs the deterministic quote check plus one judge call and no repair. It uses a real quote with a deliberately false claim, so the probe demonstrates the judgment layer rather than a pre-broken citation.

The goal is to make unsupported output harder to present and every verification decision inspectable and testable — not to claim perfect accuracy or "zero hallucinations."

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

    classDef Primary fill:#080d1a,color:#00ffff,stroke:#080d1a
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

The five agent roles and the study-guide exporter are plain Python modules, not an agent framework. Routing, retry limits, persistence, and fail-closed behavior are explicit and testable. Retrieved source text is treated as untrusted data and wrapped in escaped source blocks so instructions embedded in a PDF are not treated as trusted instructions.

| Agent | What it does |
|---|---|
| **Retrieval** (`app/agents/retrieval.py`) | FTS5 BM25 keyword search over page-aware chunks with a LIKE fallback, course isolation, and untrusted-source wrapping. No embeddings API. |
| **Quiz** (`app/agents/quiz.py`) | Drafts grounded quiz questions with rubrics and citations using validated structured output; repairs each rejected draft once; grades and repairs student answers. |
| **Verifier** (`app/agents/verifier.py`) | Normalized verbatim quote-on-page and claim-citation checks, course-scoped citations, and rubric arithmetic first, then a fresh-context LLM judge. Skips the judge when deterministic checks fail. Checks summaries deterministically (quote presence, length, and scope only) and judges the fact-checker probe. |
| **Planner** (`app/agents/planner.py`) | Pure Python mastery-weighted, largest-remainder allocation over 1–14 days; every day sums to exactly 60 minutes with a 5-minute topic floor when it fits, deterministic plan diff, plain-English "why it changed" text, and transactional replan. No LLM calls. |
| **Orchestrator** (`app/services.py`) | Anonymous workspace cookie, active-course selection, explicit demo activation (never auto-loads), PDF uploads with derived topics, background run execution with live trace updates, persisted trace events, run wall-clock deadline, bounded LRU demo cache, rate limits, and friendly quota/error mapping. |
| **Study guide export** (`app/export.py`) | Deterministic reportlab PDF from stored verified summary, checked quotes, source excerpts, mastery, plan, sources, and practice questions. No LLM calls. |

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # set GROQ_API_KEY (or GEMINI_API_KEY with LLM_PROVIDER=gemini)
env -u PYTHONPATH .venv/bin/python scripts/build_demo_course.py
env -u PYTHONPATH .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`; the health check is at `/health` or `/healthz`. The app loads `.env` automatically at startup without overriding existing environment variables. If your environment sets `PYTHONPATH` with incompatible plugins (for example ROS 2 Jazzy's `launch_testing` pytest plugin), unset it for the commands above.

### Environment variables

See `.env.example` for the full list. Key variables:

- **Provider:** `LLM_PROVIDER` (`groq`, `gemini`, or `fake`), `GROQ_API_KEY`, `GROQ_MODEL` (`openai/gpt-oss-120b` default), `GROQ_FALLBACK_MODEL` (`openai/gpt-oss-20b`), `GEMINI_API_KEY`, `GEMINI_MODEL`.
- **Verification and limits:** `VERIFY_MAX_ATTEMPTS=2`, `RUN_DEADLINE_S=120`, `MAX_UPLOAD_BYTES=52428800`, `DEMO_CACHE_MAX_ENTRIES=128`, `DEMO_DAYS_UNTIL_EXAM=10`.
- **Deployment and storage:** `COOKIE_SECURE`, `TRUST_PROXY`, `ALLOWED_ORIGINS`, `DATA_DIR`, `SEED_DIR`.

### Tests and evaluation

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q
.venv/bin/ruff check .
node --check app/static/app.js

# Deterministic offline evaluation (synthetic FakeLLMProvider guardrail checks)
env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation \
  --json-out tests/evaluation/latest_report.json \
  --markdown-out tests/evaluation/latest_report.md
env -u PYTHONPATH .venv/bin/python -m pytest tests/evaluation -q
```

CI (`.github/workflows/ci.yml`) runs `ruff check .` and `python -m pytest -q` on Python 3.12; the evaluation wrapper is part of pytest. The suite covers contracts, migrations, FTS retrieval, verifier gates, planner budgets, API workflows, uploads, provider fallback and error classification, per-draft quiz repair, async runs, UI truthfulness, security headers/Origin checks, run deadlines, bounded demo cache, atomic grade rollback/idempotency, and the evaluation suite.

## Reliability and error handling

- **Provider failures:** timeouts, rate limits, upstream errors, and invalid structured output are retried with bounded backoff and mapped to clear HTTP errors (504, 429 with `Retry-After`, 503, 502). A failed call never produces an unverified answer. When free-tier quota is exhausted, the UI shows `QUOTA_EXCEEDED` rather than faking a result.
- **Upload validation:** up to 50 MB and 100 pages per PDF (configurable via `MAX_UPLOAD_BYTES`/`MAX_PDF_PAGES`), 5 documents per course, `%PDF` magic bytes, encryption, page-count, and extractable-text checks. Scanned PDFs without a text layer are rejected rather than OCR'd.
- **Long-running work:** answers, quizzes, grades, plans, and probes run in the background (`?async=1`), so the UI can poll a run and show live trace steps and elapsed time. A wall-clock `RUN_DEADLINE_S` limit fails a run closed with HTTP 504 and persists the failed state.
- **HTTP hardening:** security headers and CSP, same-origin checks on mutating requests (with optional `ALLOWED_ORIGINS`), rate limits, sanitized unexpected errors, and additive SQLite migrations. Grade persistence, mastery updates, plan changes, and saved results commit in one `BEGIN IMMEDIATE` transaction; optional `submission_id`/`Idempotency-Key` replay returns the stored verified result without a new model call.

## Evidence

Measured results only. Synthetic evaluation and local Fake-provider tests are kept separate from any live-model observations.

| Evidence | Result | Scope / details |
|---|---|---|
| **Automated test suite** | **101 passed**; Ruff clean; `node --check app/static/app.js` clean | Verified locally on Python 3.12; one upstream Starlette deprecation warning. Covers contracts, migrations, retrieval, verifier gates, planner budgets, API workflows, uploads, provider fallback, quiz repair, async runs, security hardening (including malformed-JSON 400 handling and Gemini key-in-header), UI truthfulness, atomic grade rollback/idempotency, and the evaluation wrapper. GitHub Actions runs the lint and test gates. See [docs/FORGEHACKS_TEST_REPORT.md](docs/FORGEHACKS_TEST_REPORT.md). |
| **Synthetic evaluation** | **36 / 36 checks across 8 scenarios**; JSON and Markdown reports reproduced byte-for-byte | Offline `FakeLLMProvider` checks against the real service, SQLite schema, verifier, and planner code. Measures guardrail and workflow invariants — **not live-model accuracy or latency**. See [docs/EVALUATION.md](docs/EVALUATION.md) and [tests/evaluation/latest_report.md](tests/evaluation/latest_report.md). |
| **ForgeHacks browser smoke (Chromium)** | **11 real screenshots captured** at 1440×900 and 390×844 with zero console/page errors | Empty landing → demo course → grounded merge-sort answer + citation modal → probe `REJECTED` → 2-question quiz with one `GRADE VERIFIED` and one `GRADE NOT VERIFIED` grade → summary → trace → adaptive plan → mobile landing. Uses the dev-only deterministic demo provider (`scripts/dev_demo_server.py`); production UI and code paths are unchanged. |
| **Local real-PDF browser E2E** | Passed on desktop 1440×1000 and mobile 390×844 with no console, page, network, or HTTP errors | Earlier baseline run with a source-driven Fake provider, not live Groq. Uploaded two real lecture PDFs through the UI, verified a summary, asked and highlighted a cited source, generated and graded a 2-question quiz, reloaded the persisted quiz, and verified labeled demo-cache reuse. |

Reproduce the local checks with the commands in [Tests and evaluation](#tests-and-evaluation).

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Screenshots

All screenshots below are real renders captured from the running app with the deterministic local demo provider (`scripts/dev_demo_server.py`, dev-only) — not mockups. The same UI is served in production; only the LLM provider differs.

![ForgeHacks landing page — EMBER/INFERNO identity](docs/evidence/forgehacks/landing-screenshot.png)

*New ForgeHacks-facing landing page with EMBER/INFERNO visual identity: deep charcoal background, molten orange accents, warm off-white text, and verification state labels.*

![ForgeHacks course workspace — demo course loaded](docs/evidence/forgehacks/workspace-screenshot.png)

*Course workspace with demo PDFs, Sources panel, Study chat, and Study tools in the EMBER/INFERNO theme. Verification states use warm green (verified), hot coral (rejected), pending amber, and neutral grey.*

![Grounded answer with citation preview](docs/evidence/forgehacks/answer-citation.png)

*Grounded answer with a verified stamp, numbered citations, and a hover quote preview. The Evidence Gate trace shows retrieval, drafting, and verification steps.*

![Citation highlight in the source page](docs/evidence/forgehacks/citation-highlight-modal.png)

*Clicking a citation opens the source page with the verbatim quote highlighted in bright amber.*

![Evidence Gate rejection of the fact-checker probe](docs/evidence/forgehacks/evidence-gate-rejection.png)

*The fact-checker probe sends a deliberately false claim with a real quote. The verifier rejects it with a **REJECTED** stamp and explains the contradiction.*

![Quiz — verified grade](docs/evidence/forgehacks/quiz-grade-verified.png)

*Verified quiz grade with **GRADE VERIFIED** warm green stamp, rubric feedback, and plan update.*

![Quiz — rejected grade](docs/evidence/forgehacks/quiz-grade-rejected.png)

*Rejected quiz grade with **GRADE NOT VERIFIED** coral/red stamp. The grade was not saved and did not change mastery or the plan.*

![Quiz summary — verified and rejected](docs/evidence/forgehacks/quiz-summary.png)

*Quiz summary counts only verified grades. Rejected or skipped questions are left out of the verified total.*

![Verification trace timeline](docs/evidence/forgehacks/verification-trace.png)

*Structured trace timeline showing the bounded repair attempt and fail-closed withholding when the judge rejects a grade.*

![Adaptive study plan with topic mastery and day-by-day timeline](docs/evidence/forgehacks/study-plan.png)

*Adaptive study plan with verified topic mastery bars, day-by-day minute allocation, and plain-English reasons for plan changes.*

![Mobile landing page](docs/evidence/forgehacks/mobile-landing.png)

*Responsive mobile layout at 390×844 with pane tabs and the same core workflows.*

![ForgeHacks identity/logo/wordmark/favicon](docs/evidence/forgehacks/forgehacks-identity.svg)

*ForgeHacks December 2026 EMBER/INFERNO identity: wordmark, emblem, and verification state chips. A rendered 1200×630 thumbnail is at [docs/evidence/forgehacks/forgehacks-thumbnail.png](docs/evidence/forgehacks/forgehacks-thumbnail.png).*

## Limitations

- **Ephemeral hosting:** uploaded PDFs, workspace state, and the SQLite database live on local disk. On hosts with ephemeral storage (such as a free-tier web service like the included `render.yaml` target), they are wiped on restart or redeploy. The demo course is restored from `seed/demo_course.json` at startup but appears in a workspace only after explicit **Try the demo course** or **Test the fact-checker** activation.
- **Keyword retrieval only:** FTS5 BM25 matches keywords; there is no semantic or embedding-based search, so questions must share useful terms with the notes or be rephrased. Scanned images without an extractable text layer are rejected rather than OCR'd.
- **Anonymous workspaces:** an HttpOnly cookie isolates each browser workspace, with per-workspace and per-IP rate limits. There are no accounts, payments, or long-term storage. Do not upload confidential documents to a public deployment. Resetting a workspace clears that workspace's courses, uploads, plans, runs, and saved state; other workspaces are untouched.
- **Single-process prototype limits:** the run worker pool (`MAX_WORKERS=2`), rate-limit buckets, and demo cache are process-local; SQLite and uploads live on local disk. Horizontal scaling would need shared persistence, a durable job queue/cache/rate limiter, and retention cleanup (no cleanup job exists yet).
- **Runs have a deadline, not cancellation:** `RUN_DEADLINE_S` fails a run closed, but there is no user-triggered cancel endpoint, and queued work can wait behind two workers.
- **Verification limits:** deterministic quote checks do not prove semantic truth; the LLM judge is model-dependent and can miss unsupported claims or over-reject valid repairs. Course summaries use deterministic quote/length/scope checks only. Grading is fail-closed for mechanical and judge-detected errors, not a guarantee of human-equivalent grading.
- **Free-tier latency and quota:** multi-call workflows can wait through 429 retries, return fewer verified quiz questions than requested, or show `QUOTA_EXCEEDED` if retries are exhausted. The fact-checker probe needs a live judge call; on a cold or quota-exhausted instance it shows an error rather than faking a rejection.
- **Model configuration:** code defaults to Groq `openai/gpt-oss-120b` with `openai/gpt-oss-20b` fallback on persistent 429; the actual model depends on the environment variables set at deployment. Google Gemini is an optional env-switchable provider. `FakeLLMProvider` is a deterministic test-only provider.

## Documentation

| Document | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Detailed architecture, Mermaid diagrams, verification flow, data model, orchestration, security, and scaling limits |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Offline deterministic evaluation methodology and results (labeled synthetic; not live-model accuracy) |
| [tests/evaluation/latest_report.md](tests/evaluation/latest_report.md) | Human-readable per-check results from the deterministic evaluation suite |
| [docs/FORGEHACKS_RULES_AND_ELIGIBILITY.md](docs/FORGEHACKS_RULES_AND_ELIGIBILITY.md) | Official ForgeHacks December 2026 rules, eligibility, and reuse disclosure |
| [docs/FORGEHACKS_BASELINE.md](docs/FORGEHACKS_BASELINE.md) | Pre-change git state, test baselines, seed inventory, and UI/docs evidence |
| [docs/FORGEHACKS_SUBMISSION.md](docs/FORGEHACKS_SUBMISSION.md) | Submission preparation checklist and requirements |
| [docs/FORGEHACKS_FINAL_CHECKLIST.md](docs/FORGEHACKS_FINAL_CHECKLIST.md) | Final verification before submission |
| [docs/FORGEHACKS_TEST_REPORT.md](docs/FORGEHACKS_TEST_REPORT.md) | Test execution and results summary |
| [docs/FORGEHACKS_DEMO_SCRIPT.md](docs/FORGEHACKS_DEMO_SCRIPT.md) | Demo video script, storyboard, recording checklist, and recommended title/description |
| [docs/FORGEHACKS_ELIGIBILITY_DISCLOSURE.md](docs/FORGEHACKS_ELIGIBILITY_DISCLOSURE.md) | Draft Devpost Discussions eligibility disclosure/question (not posted) |
| [docs/FORGEHACKS_DEPLOYMENT.md](docs/FORGEHACKS_DEPLOYMENT.md) | `render.yaml` audit, hosted auto-deploy verification, live smoke results, and manual deployment notes |
| [docs/FORGEHACKS_SECURITY_AUDIT.md](docs/FORGEHACKS_SECURITY_AUDIT.md) | Security and hardening audit, fixes applied, and honest limitations |
| [docs/FORGEHACKS_READINESS_REPORT.md](docs/FORGEHACKS_READINESS_REPORT.md) | Final readiness status and remaining actions |
| [docs/archive/README.md](docs/archive/README.md) | Historical Zyrelyx-era records (not active ForgeHacks material) |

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
| Render | `render.yaml` | Optional deployment template |
| GitHub Actions | `.github/workflows/ci.yml` | Lint and test CI |

**Models (remote APIs only, no local weights):** Groq is the default provider (`openai/gpt-oss-120b` default with `openai/gpt-oss-20b` fallback on persistent 429). Google Gemini `gemini-3.5-flash-lite` is an optional env-switchable provider. `FakeLLMProvider` is a deterministic test-only provider for offline tests and evaluation. No embeddings model or vector database is used in the retrieval path.

All application code, prompts, UI icons, and the four CS 210 demo lectures (Markdown sources and reportlab-generated PDFs in `seed/`) are original work, released under the [MIT License](LICENSE). Third-party components retain their own licenses; Python dependencies are pinned in `requirements.txt` and listed in `pyproject.toml`.