# Study Copilot — Architecture

**Tagline:** Evidence-gated exam prep  
**Scope:** Current application and test code (101 local tests; CI passed on the baseline), verified against the repository code and the local test/evaluation gates described in [EVALUATION.md](EVALUATION.md). ForgeHacks visual identity: EMBER/INFERNO.

Study Copilot is a single FastAPI process with a static vanilla frontend and a SQLite database. Its defining property is an **evidence gate**: model output is accepted only after deterministic citation/claim/rubric checks and, when those pass, a fresh-context LLM judge. Unsupported answers, quiz questions, summaries, and grades are withheld or dropped instead of shown or saved. Answers and grades get at most one repair; each rejected quiz draft gets one repair attempt. Course summaries use deterministic quote checks only (no LLM judge or repair), and the fact-checker probe runs one judge call with no repair. Decisions are recorded in structured trace events.

## 1. System architecture

```mermaid
graph TD
    Browser["Browser: three-pane Study Desk UI<br/>vanilla HTML, CSS, JS (textContent-only DOM)"]
    API["FastAPI boundary (app/main.py)<br/>routes, workspace cookie, Origin check,<br/>security headers, rate limits, error mapping"]
    ORCH["Orchestrator (Service, app/services.py)<br/>workflows, background executor,<br/>run records, structured trace events,<br/>bounded LRU demo cache"]
    RET["Retrieval agent<br/>FTS5 BM25 search, source wrapping,<br/>grounded answer draft and repair"]
    QUIZ["Quiz agent<br/>question draft and repair,<br/>grade draft and repair"]
    VER["Verifier agent<br/>normalized quote-on-page, claim and rubric checks,<br/>fresh-context LLM judge"]
    PLAN["Planner agent<br/>deterministic 60 min/day allocation,<br/>plan diff, versioned replan"]
    EXPORT["Study guide exporter<br/>deterministic reportlab PDF<br/>from stored verified data"]
    GATEWAY["LLM gateway (app/llm/)<br/>Groq, optional Gemini, Fake for tests"]
    GROQ["External: Groq API<br/>openai/gpt-oss-120b with fallback<br/>openai/gpt-oss-20b on persistent 429"]
    GEMINI["External: Google Gemini API<br/>optional provider"]
    DB[("SQLite WAL + FTS5 (app/db.py)<br/>workspaces, courses, documents, pages, chunks,<br/>topics, quizzes, answers, mastery,<br/>course_summaries, plan versions/changes,<br/>runs, trace_events")]
    SEED["Read-only seed bundle<br/>seed/demo_course.json + four original<br/>CS 210 lecture PDFs"]

    Browser -->|"GET /, /static/*, /api/*"| API
    API --> ORCH
    ORCH --> RET
    ORCH --> QUIZ
    ORCH --> VER
    ORCH --> PLAN
    ORCH --> EXPORT
    ORCH --> GATEWAY
    RET --> DB
    QUIZ --> DB
    VER --> DB
    PLAN --> DB
    EXPORT --> DB
    ORCH --> DB
    GATEWAY --> GROQ
    GATEWAY --> GEMINI
    SEED --> DB

    classDef Primary fill:#00ffff,color:#000,stroke:#080d1a
    classDef Gateway fill:#ee82ff,color:#fff,stroke:#080d1a
    classDef DataLayer fill:#ff1493,color:#fff,stroke:#080d1a
    classDef External fill:#444,color:#ccc,stroke:#666

    subgraph Legend["Legend"]
        direction LR
        L1["Primary = agents and orchestrator"]:::Primary
        L2["Gateway = FastAPI boundary and LLM gateway"]:::Gateway
        L3["DataLayer = SQLite, FTS5 and seed bundle"]:::DataLayer
        L4["External = browser and remote model APIs"]:::External
    end

    class ORCH,RET,QUIZ,VER,PLAN,EXPORT Primary
    class API,GATEWAY Gateway
    class DB,SEED DataLayer
    class Browser,GROQ,GEMINI External
    style Legend fill:#080d1a,color:#00ffff,stroke:#00ffff
```

The five code-level roles (Orchestrator, Retrieval, Quiz, Verifier, Planner) are plain Python modules, not an agent framework. This is deliberate: routing, retry limits, persistence, and fail-closed behavior are explicit and testable.

## 2. Trust pipeline: the evidence gate

Answers, quiz questions, and grades use the full gate: **deterministic checks first, LLM judge only after they pass, a bounded repair, then fail closed**. Course summaries use deterministic length/quote/page/course-scope checks only (no LLM judge and no repair), and the probe runs the deterministic quote check plus one judge call with no repair.

```mermaid
flowchart LR
    Draft["Model draft<br/>validated Pydantic contract"] --> Det["Deterministic checks<br/>verbatim quote-on-page, course scope,<br/>claim-citation mapping, rubric arithmetic"]
    Det -->|"fails"| Repair{"Repair attempts left?<br/>VERIFY_MAX_ATTEMPTS = 2"}
    Det -->|"passes"| Judge["Fresh-context LLM judge<br/>supported or unsupported + issues"]
    Judge -->|"supported"| Accept["Accept and persist/show<br/>with verification evidence"]
    Judge -->|"unsupported"| Repair
    Repair -->|"yes: one repair (per rejected quiz draft)"| Redraft["Repair draft from cited sources"] --> Det
    Repair -->|"no"| Withhold["Fail closed<br/>withhold answer / drop question /<br/>do not save grade or mutate plan"]
    Accept --> Trace["Structured trace events<br/>kind, attempt, details, latency"]
    Withhold --> Trace

    classDef Primary fill:#00ffff,color:#000,stroke:#080d1a
    classDef Gateway fill:#ee82ff,color:#fff,stroke:#080d1a
    classDef DataLayer fill:#ff1493,color:#fff,stroke:#080d1a
    classDef External fill:#444,color:#ccc,stroke:#666

    class Draft,Redraft,Det,Repair,Judge,Accept,Withhold Primary
    class Trace DataLayer
```

Key properties verified in code and tests:

- **Verbatim quote check.** `app/agents/verifier.py` normalizes text (NFKC, curly quotes/dashes, casefold, whitespace) and requires the quoted string to occur on the cited page. `check_citations` also enforces that the document belongs to the active course (`doc_in_course`) and returns a course-scope issue without leaking the foreign document ID.
- **Claim-level verification.** `GroundedAnswer` carries optional `claims` (`AnswerClaim`: claim text + 0-based `citation_indexes`). `check_claims` returns per-citation and per-claim pass/fail evidence with issues. Answers without explicit claims are checked as one claim supported by all citations, preserving compatibility with older fixtures.
- **Rubric validation and traceability.** `validate_grade` rejects missing/extra rubric criteria, duplicate indices, out-of-range points, non-positive rubric points, and awarded totals that do not match or exceed the rubric maximum. `grade_traceability` returns per-criterion checks plus an arithmetic summary (`awarded_points`, `rubric_sum`, `rubric_max`, `arithmetic_matches`). `verify_grade_detailed` exposes `rubric_checks`, `arithmetic`, `judge_issues`, `judge_called`, and `verdict` in the result and trace.
- **Judge is skipped on deterministic failure.** If a quote is tampered, on the wrong page, empty, out of course, or a grade's arithmetic/citations are invalid, the LLM judge is not called; the workflow goes straight to the bounded repair or fail-closed path.
- **Bounded repair.** `VERIFY_MAX_ATTEMPTS=2` gives answers and grades attempt 1 plus at most one repair attempt. In quizzes, every draft that fails the deterministic citation check gets its own single repair and re-check, so one paraphrased quote does not drop the quiz below the minimum. If a repaired draft still fails, the answer is withheld (`I couldn't confirm this from your notes`), the quiz is withheld when fewer than `QUIZ_MIN_QUESTIONS` verified questions survive (`QUIET_VERIFIER`), and a grade is not saved.
- **Probe via the same gate.** `Test the fact-checker` sends a deliberately false claim paired with a real Lecture 4 page 4 quote. The deterministic quote check passes; the LLM judge rejects the claim. No natural generation failure is staged.
- **Prompt-injection boundary.** PDF text is untrusted data. `wrap_source` removes literal `</source` and escapes angle brackets before wrapping chunks in `<source ...>` tags; prompts repeat that instructions inside sources must be ignored.

## 3. Workflows

| Workflow | Entry point | Steps | LLM calls | Failure behavior |
|---|---|---|---|---|
| **Ask** | `POST /api/ask` → `Service.ask` | Retrieve FTS5 chunks for the active course → draft `GroundedAnswer` → deterministic claim/citation checks → judge if valid → optional one repair → persist/show or withhold with pages to read | Draft + judge; repair + re-check when rejected | Unsupported or unanswerable answers withheld with reason; unverified text never shown. No matching notes returns `no_matching_notes` with pages when available. |
| **Quiz** | `POST /api/quiz` → `Service.quiz` | Determine topics (weak-topic focus optional) → retrieve context → draft batch of 2–6 questions → deterministic citation check skips judge for invalid drafts → batch judge on valid drafts → each deterministically flagged draft gets one repair via `verify_answer_detailed` → drop rejected leftovers → save the verified survivors (at least `QUIZ_MIN_QUESTIONS`) | Draft + batch judge; optional repair + re-check per rejected draft | Below minimum verified questions returns `QUIET_VERIFIER`; no partial quiz is shown. A quiz may contain fewer than the requested count if only the minimum survives. |
| **Grade** | `POST /api/grade` → `Service.grade` | Grade draft against stored rubric/question/citations → deterministic rubric arithmetic + citation checks → judge if valid → optional one repair → on success save `answers` row with `verification_json`, update mastery, replan once | Grade draft + judge; repair + re-check when rejected | Rejected grade returns `saved: false`, `withheld: true`, issues and verification details; no answer row, no mastery update, no plan version change. |
| **Plan** | `POST /api/plan` → `Service.plan` | Deterministic `planner.replan` with optional exam date → writes new `plan_versions` + `plan_changes` row | None | Validation error for invalid exam date; otherwise deterministic output. |
| **Fact-checker probe** | `POST /api/probe` → `Service.probe` | Always run on the demo course (switches explicitly if the active course is not demo) → deterministic quote check → judge contradiction | One judge call | Provider failure returns a typed error; cached demo probe results are reused across demo workspaces. |
| **Upload** | `POST /api/upload` → `Service.upload` | Validate `%PDF`, size, encryption, page count, readable text → create own course when empty or demo is active → at most one `overview` call for summary + topics → derive topics from headings when ≥2 headings exist, otherwise overview topics or filename fallback → store document/pages/chunks/topics → verify summary deterministically (or build deterministic extractive fallback) → store verified summary or hide unverified → invalidate demo cache and clear summary → replan | At most one overview call per upload; zero if unconfigured/unavailable | Invalid PDF returns a clear 400/413 error; unverified summary is stored as unverified and never returned; deterministic extractive summary is verified and stored when the overview call is unavailable. |
| **Demo activation** | `POST /api/courses/demo` → `Service.activate_demo` | Clone/activate the CS 210 demo course for the workspace: four demo documents, four topics, 10-day plan, verified course summary | None | Demo is never auto-loaded on first visit; Reset removes it and it returns only on explicit activation or `Test the fact-checker`. |
| **Study guide PDF** | `GET /api/export/study-guide.pdf` → `Service.study_guide_pdf` | Build reportlab PDF from stored verified summary, checked quotes, topic-matched source excerpts, mastery, plan, sources, and practice questions/answer key | None | Rejects empty/no-summary courses with a clear error. |
| **Reset** | `POST /api/reset` → `Service.reset_workspace` | Delete workspace courses, user uploads, plans, quizzes, runs, trace events, summaries, mastery; clear demo cache; leave other workspaces untouched | None | Returns `{reset: true, course_id: null}`; UI returns to the empty start screen. |

## 4. Orchestration, runs, and trace events

`Service._execute` and `_run_execute` in `app/services.py` wrap every LLM workflow with a persisted run record and structured trace.

- **Run records** live in `runs` (`id`, `workspace_id`, `course_id`, `kind`, `status`, `result_json`, `error_code`, `error_message`, timestamps). Sync requests execute inline; `?async=1` submits to a 2-worker `ThreadPoolExecutor` (`MAX_WORKERS=2`) and the UI polls `/api/runs/{run_id}` and `/api/runs/latest`.
- **Trace events** live in `trace_events` with `seq`, `agent`, `from_agent`, `action`, `kind`, `attempt`, `event_version`, `status`, `latency_ms`, `summary`, `details_json`, `created_at`. Existing databases are migrated additively at startup (`ALTER TABLE ... ADD COLUMN` for `kind`, `attempt`, `event_version`, and `answers.verification_json`).
- **Event kinds** used by workflows: `run_started`, `retrieval`, `draft`, `verify`, `repair`, `grade`, `replan`, `withheld`, `model`, `run_finished`. `kind` is assigned explicitly or mapped from the action name; `event_version` is `1` for the current schema.
- **Structured details** include source doc IDs/pages, claim checks and citation checks for answers, rubric checks/arithmetic/judge issues for grades, issues/attempt for repairs and withholdings, version/changes for replans, and model metadata (`model`, `provider`, `primary_model`, `fallback_used`, `models_used`) on `model_used`. Per-call token usage is returned in `LLMResult.usage` but is not persisted on trace events. Document IDs in event payloads/summaries are humanized to display labels before persistence.
- **Wall-clock deadline.** `RUN_DEADLINE_S` (default 120 s) is enforced inside a run. `run_started` records `deadline_s`. Non-lifecycle emits, trace finishes, and post-work checks raise `AppError(504, "RUN_DEADLINE", ...)` when the deadline is exceeded. The failure is persisted on the run (`status=failed`, `error_code=RUN_DEADLINE`) and `run_finished` carries `error_code`; a failed result is not cached.
- **Bounded demo cache.** Demo results for `ask` and `probe` are cached across demo workspaces in an `OrderedDict` LRU keyed by action parameters, course, and document signature; the size is bounded by `DEMO_CACHE_MAX_ENTRIES` (default 128). Cache hits return `cached: true`, make no LLM calls, and create no run. Any upload/reset invalidates the cache. Non-demo workspaces never use the shared cache. Quizzes deliberately bypass this shared cache because each quiz persists workspace-owned `quiz_id`/question IDs and `focus_weak` quizzes depend on per-workspace mastery.
- **Error mapping.** `AppError` responses are uniform `{error: {code, message}}` with optional `Retry-After`. Provider failures map to typed codes: `LLMTimeout → 504`, `LLMRateLimited → 429` (`QUOTA_EXCEEDED`, with `Retry-After`), `LLMUnavailable → 503`, `LLMInvalidOutput → 502`. Missing API keys raise the generic unavailable path and reject ask/quiz/grade/probe with `503 LLM_UNAVAILABLE` (not a separate `LLM_CONFIG_MISSING` code), while uploads still work through the deterministic fallback summary. Groq HTTP 400 with `error.code == "json_validate_failed"` (for example, truncated structured output) maps to `LLMInvalidOutput` without retrying; other HTTP 400s map to `LLMUnavailable`.

## 5. Provider gateway

`app/llm/` defines `BaseLLM` and `LLMResult` (parsed Pydantic output, latency, model, provider, optional usage).

- **GroqProvider** (default): direct REST calls to Groq chat completions with strict JSON schema output. All structured calls use `LLM_MAX_OUTPUT_TOKENS` (default 4096) so reasoning-model JSON is not truncated by tight per-call caps; HTTP 400 `json_validate_failed` maps to `LLMInvalidOutput`. Bounded exponential backoff with jitter on 429/5xx/timeouts; honors `Retry-After` capped at 10 s; on persistent 429 for the primary model, retries once with `GROQ_FALLBACK_MODEL` (`openai/gpt-oss-20b`). Thread-local metadata records model/fallback usage for `model_used` trace events. API keys are never included in error messages.
- **GeminiProvider** (optional `LLM_PROVIDER=gemini`): direct REST calls with `response_json_schema`, retries/backoff and thread-local metadata. The app's retrieval path does **not** use embeddings; FTS5 is the only retrieval index.
- **FakeLLMProvider**: queue-based deterministic provider for tests, evaluation scenarios, and offline development. Results from offline evaluation are explicitly labeled synthetic in [EVALUATION.md](EVALUATION.md).

## 6. Retrieval and source handling

- **Ingestion.** `app/pdfutil.py` checks size (`MAX_UPLOAD_BYTES=50 MB` default, env-configurable), `%PDF` magic bytes, encryption, page count (`MAX_PDF_PAGES=100`), and extractable text (≥50 chars; scanned PDFs rejected with `PDF_SCANNED`). The active `max_upload_bytes` limit is exposed in `/api/state` so the UI copy stays in sync with any env override. Pages are cleaned and chunked per page with overlap (`target_words=180`, `overlap_words=35`) so a chunk never crosses a page boundary.
- **Search.** `app/agents/retrieval.py` tokenizes queries with stopword filtering, builds a safe quoted FTS5 `OR` match expression, ranks with `bm25`, filters by active course via `course_documents`, and falls back to `LIKE` when FTS5 is unavailable. There is no embedding API or vector store.
- **Context.** Retrieved chunks are wrapped as untrusted `<source doc_id page>` blocks. Limits keep context small for free-tier token budgets.

## 7. Planner

`app/agents/planner.py` is deterministic Python with no LLM calls.

- **Horizon:** days until exam are clamped to 1–14; default is 10 days when no valid exam date is set (`DEMO_DAYS_UNTIL_EXAM=10` for the demo).
- **Daily budget:** `DAILY_STUDY_MINUTES = 60`, `MIN_TOPIC_MINUTES = 5`. A 5-minute floor is applied only when `topics * 5 <= 60`; remaining minutes are allocated by weakness weight `1 + 2 * (1 - mastery) + 0.25` for unattempted topics (floor 0.5), mastery = `earned / possible` or `0.5` when unattempted. Leftover minutes are distributed one minute at a time by largest remainder with deterministic tie-breaking (remainder, weight, topic order). Every day's items sum to exactly 60 minutes for 1, 2, 5, 10, and 14 topics (covered by the evaluation suite and planner tests).
- **Schedule:** the same per-day allocation is emitted for each day, ordered weakest topic first; the plan summary includes days, daily minutes, and weak topics.
- **Versioning:** `replan` runs in a `BEGIN IMMEDIATE` transaction, inserts a new `plan_versions` row, computes a signed minute-delta diff against the previous version, and inserts a `plan_changes` row with plain-English reason text. Rejected grades never call `replan`; accepted grades call it once.

## 8. Data model and state

SQLite in WAL mode with foreign keys and `busy_timeout=5000` (`app/db.py`). `Database.init()` creates tables idempotently and applies additive migrations for existing databases.

| Group | Tables |
|---|---|
| Workspace and courses | `workspaces`, `courses`, `documents`, `course_documents` |
| Source text and retrieval | `pages`, `chunks`, `chunks_fts` (FTS5 virtual table) or `chunks_fts_fallback` |
| Learning content | `topics`, `quizzes`, `questions`, `answers`, `mastery`, `course_summaries` |
| Planning | `plan_versions`, `plan_changes` |
| Run and audit trail | `runs`, `trace_events` |

Workspace isolation is enforced in data-access queries (courses, runs, pages, study guides, plans, quizzes, grades) and tested in `tests/test_api.py` and `tests/evaluation/scenarios.py`. Quizzes/questions/answers carry JSON columns for rubric/citations/verification evidence; `answers.verification_json` was added additively and backfilled as `NULL` for legacy rows.

## 9. HTTP boundary, security, and UX constraints

- **Workspace identity:** an anonymous `HttpOnly`, `SameSite=Lax` cookie (`study_copilot_ws`) created on first mutating/stateful request; `COOKIE_SECURE` (or `X-Forwarded-Proto=https`) controls the `Secure` flag. Read-only endpoints (`/api/runs/latest`, `/api/runs/{id}`, `/api/sources/...`) do not mint workspaces. Stale cookies are replaced when a new workspace is minted.
- **Origin validation:** security middleware rejects mutating requests (`POST`/`PUT`/`PATCH`/`DELETE`) whose `Origin` is not same-origin (host/proto, with `X-Forwarded-Host`/`X-Forwarded-Proto` support when `TRUST_PROXY=true`) or listed in `ALLOWED_ORIGINS`. `Origin: null` is rejected; requests without an `Origin` header are allowed for non-browser clients. Rejections return HTTP 403 `BAD_ORIGIN` and mint no cookie.
- **Security headers:** `Content-Security-Policy` limited to `'self'` plus Google Fonts (`script-src 'self'`, no inline script/style, `frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Cross-Origin-Opener-Policy: same-origin`. `/docs` and `/redoc` receive a separate relaxed CSP so Swagger/ReDoc CDN assets load.
- **Rate limits:** in-process per-workspace and per-IP sliding windows for runs and uploads (`RATE_RUNS_PER_MIN_WORKSPACE`, `RATE_RUNS_PER_MIN_IP`, `RATE_UPLOADS_PER_10MIN_IP`). Client IP uses the first `X-Forwarded-For` value when `TRUST_PROXY=true`, otherwise the socket peer. These are coarse prototype limits, not DDoS protection.
- **Input parsing:** JSON endpoints parse through `_json_body`, which turns malformed JSON or non-object bodies into HTTP 400 `BAD_JSON` instead of an unhandled 500. Length limits use the active `Settings` object.
- **Frontend:** one HTML template + `app/static/app.js` + `app/static/app.css`, no frontend framework or bundler. DOM is built with `textContent`/`createElement` only (no `innerHTML`). EMBER/INFERNO theme (deep charcoal surfaces, molten orange primary, warm off-white text); molten orange is reserved for the single primary action on the empty screen; verification states use warm green (verified), coral/red (rejected), pending amber, and neutral grey, always with a text label/icon in addition to color. `Press Start 2P` appears once in CSS (app name), three panes collapse to tabs on narrow screens, and the trace card is first in the right column and auto-expands during runs. The UI never auto-loads the demo; the empty screen offers **Upload your PDF** and **Try the demo course**.
- **API routes:** `/health`, `/healthz`, `/`, `/api/state`, `/api/ask`, `/api/quiz`, `/api/grade`, `/api/plan`, `/api/probe`, `/api/runs/latest`, `/api/runs/{run_id}`, `/api/sources/{doc_id}/pages/{page}`, `/api/export/study-guide.pdf`, `/api/upload`, `/api/courses`, `/api/courses/demo`, `/api/courses/select`, `/api/reset`. Async execution is selected with `?async=1`.

## 10. Evaluation and verification evidence

- **Automated suite:** 101 tests (`env -u PYTHONPATH .venv/bin/python -m pytest`), `ruff check .` clean, `node --check app/static/app.js` clean. Tests cover contracts, migrations, FTS retrieval, verifier gates, planner budgets, API workflows, uploads, provider fallback and output-budget/error classification, per-draft quiz repair, async runs, UI copy/design invariants, hardening (headers, Origin, deadline, LRU cache, grade verification persistence, malformed-JSON 400 handling, active-settings limits), Gemini key-in-header handling, and the evaluation wrapper. See [FORGEHACKS_SECURITY_AUDIT.md](FORGEHACKS_SECURITY_AUDIT.md).
- **Deterministic evaluation suite:** `tests/evaluation/` runs 8 scenarios and 36 checks offline with `FakeLLMProvider` against the real service/database/planner/workflow code; the committed `latest_report.json` and `latest_report.md` are byte-identical to fresh runs. Results are synthetic guardrail checks, not live-model accuracy (see [EVALUATION.md](EVALUATION.md)).
- **Local browser smoke (fake provider):** desktop and mobile checks passed for empty-first start, demo activation, fact-checker `REJECTED`, grounded ask with citation, quiz + wrong-answer grade `GRADE VERIFIED` + plan change + trace `verify_grade`/`replan`, reset returning to empty, and mobile tabs, with no console/page/network errors. The ForgeHacks capture run (`scripts/capture_forgehacks_screenshots.py` against `scripts/dev_demo_server.py`) produced 11 real screenshots in `docs/evidence/forgehacks/` with zero console/page errors.
- **Live-model checks:** any live Groq/Gemini checks are small-sample qualitative observations, kept separate from the synthetic evaluation and Fake-provider E2E evidence. Free-tier 429 waits and possible `QUOTA_EXCEEDED` responses remain live risks.

## 11. Known scalability limits and production path

Current limits are deliberate for a hackathon prototype and are stated plainly:

- **Single process:** run executor (`MAX_WORKERS=2`), rate-limit buckets, and demo cache are in-process; horizontal scaling would need a shared queue/cache/rate-limit store and sticky or external workspace/session handling.
- **SQLite + local uploads:** WAL handles a single-instance workload well; free-tier hosts often have ephemeral disk. Production needs persistent storage/object storage and backups; old workspaces/uploads/runs have no retention cleanup yet.
- **Run cancellation:** runs have a wall-clock deadline but no user-triggered cancel endpoint; queued work behind two workers can wait.
- **Retrieval:** FTS5 keyword search only; no embeddings, hybrid search, or OCR for scanned PDFs. Questions must share useful terms with the notes.
- **Identity and billing:** anonymous cookie workspaces; no accounts, roles, payments, or long-term sync. No confidential-document guarantee on the public demo.
- **Model quality:** the evidence gate catches specific mechanical failures and unsupported drafts per the judge, but does not guarantee human-equivalent grading. Live quota/queue latency remains a free-tier constraint.

A production path would add persistent managed Postgres/object storage, a durable job queue with cancellation and per-tenant quotas, Redis-backed rate limiting/cache, authentication and retention controls, OCR + hybrid retrieval behind the same verifier gate, and live-model evaluation with published prompts, dates, raw outputs, and human-graded rubrics. None of these are claimed as built today.

## 12. Code map

| Path | Responsibility |
|---|---|
| `app/main.py` | FastAPI routes, security headers, Origin check, workspace cookie, rate-limit calls, error handler |
| `app/services.py` | `Service`: workspace/course lifecycle, demo seeding/cache, uploads, overview/summary, workflows, async runs, trace events, deadline, verification persistence |
| `app/agents/retrieval.py` | FTS5/LIKE retrieval, source context, answer draft/repair |
| `app/agents/quiz.py` | Question draft/repair, grade draft/repair |
| `app/agents/verifier.py` | Citation/claim/rubric checks, judges, question batch verification, grade traceability, integrity probe |
| `app/agents/planner.py` | Deterministic schedule allocation, diff, transactional replan |
| `app/contracts.py` | Pydantic v2 output contracts |
| `app/prompts.py` | System prompts including untrusted-source instruction |
| `app/db.py` | SQLite schema, additive migrations, FTS5 setup |
| `app/pdfutil.py`, `app/textutil.py` | PDF extraction/validation, normalization, chunking, source wrapping |
| `app/llm/` | Groq, Gemini, Fake providers and shared base types |
| `app/export.py` | Deterministic reportlab study-guide PDF |
| `app/templates/index.html`, `app/static/` | Three-pane UI, styles, DOM/trace rendering |
| `tests/` | 101-test suite including `test_hardening.py`, `test_groq.py`, `test_ui.py`, and `tests/evaluation/` |
| `scripts/dev_demo_server.py`, `scripts/capture_forgehacks_screenshots.py` | Dev-only deterministic demo server and Playwright screenshot flow |
| `scripts/build_demo_course.py`, `seed/` | Demo course builder and original CS 210 lecture bundle |
| `docs/` | Architecture, evaluation, and supporting documentation |
