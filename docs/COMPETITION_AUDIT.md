# Study Copilot — Zyrelyx Competition Audit

Audit date: **2026-12-25** (historical baseline audit). Baseline audited: `main` @ `8a92a46` (tag `v1.0-submission`), 69 passing tests, live app at <https://study-copilot-xd5s.onrender.com/>. Working branch: `competition/zyrelyx`.

> **Historical record — superseded for current status.** Since this baseline audit, Phases A–D and H1 were pushed/deployed as `a7adb01`, and commits through `381c800` added live-quiz token-budget/error-classification and per-draft repair fixes, atomic/idempotent grade persistence, sanitized errors, safe `/health` build id, and truthful UI/traces (98 tests; pushed to `origin/main` and `origin/competition/zyrelyx`, CI passed; Render deployment of `381c800` verified at 2026-12-26 00:22 UTC via `/health` build id and read-only checks, live-Groq E2E on `381c800` not rerun). See [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md) for the authoritative current state, verdict, score, and remaining actions.

This audit is deliberately blunt. It separates what the code actually does from what the existing write-up claims, then ranks improvements by judging weight and risk. Requirement-by-requirement compliance is in `docs/COMPETITION_REQUIREMENTS.md`.

## 1. What the system actually is

- **Single FastAPI process** (`app/main.py`) over a `Service` object (`app/services.py`), SQLite + FTS5 (`app/db.py`), vanilla static frontend (`app/static/app.js`, `app/static/app.css`, `app/templates/index.html`), and a provider abstraction (`app/llm/`: Groq, optional Gemini, Fake for tests).
- **Five code-level roles**: Orchestrator (workflow + trace), Retrieval (FTS5 search / context), Quiz (question drafting), Verifier (deterministic checks + LLM judge + one repair), Planner (deterministic schedule/replan). These are plain Python functions/classes, not an agent framework.
- **Workflows**: Ask (retrieve → draft answer with citations → verify → optional single repair → withhold if still unsupported), Quiz (draft batch → per-question deterministic + batched LLM judge → at most one repair round → reject leftovers), Grade (grade draft → rubric arithmetic + citation check → LLM judge → on success replan), Integrity probe (fact-checker), Demo course seeding, PDF upload/ingest, study-guide PDF export.
- **Run records + trace events** in SQLite (`runs`, `trace_events`), async execution through a 2-worker thread pool, polling from the UI.
- **No embeddings, no vector store, no agent framework, no OCR, no accounts.** Retrieval is FTS5 keyword search over per-page chunks.

## 2. Judging-criterion scorecard

| Criterion (weight) | Current grade | Why | What would move it |
|---|---|---|---|
| Technical Architecture & Engineering Depth (35%) | **Solid, not yet top-tier** | Real deterministic checks before LLM judgment, Pydantic contracts, bounded repair retries, provider fallback, run records, upload validation, SQLite transactions. But traces are mostly action strings, verification is whole-answer rather than claim-mapped, planner arithmetic can drift, and no run deadline exists. | Structured lifecycle trace with stable event schema and per-claim verification evidence; fix planner math; document architecture accurately with a diagram; add evaluation suite. |
| Innovation & Originality (25%) | **Good, defensible but narrow** | The differentiator is the **evidence gate**: unsupported answers are withheld, unsupported quiz items are dropped, rejected grades don't change the plan, and the fact-checker is a visible one-click proof. This is stronger than "RAG with citations". Do not claim citations/RAG/LLM-as-judge are new. | Make the verification record claim-level and inspectable end-to-end; make the probe/trace legible as a trust artifact. |
| Real-World Utility & Scalability (25%) | **Useful prototype; scalability honestly limited** | Empty-first flow, PDF uploads, demo course, quizzes, grading, adaptive plan, study-guide export, student-friendly latency messaging. Limits: anonymous cookie workspaces, ephemeral SQLite/uploads on Render free tier, in-process rate limits, 2 workers, no OCR/scanned PDFs, keyword-only retrieval, no accounts/sync. | State limits clearly; harden request/run limits, security headers, retention/cleanup; show measurable reliability with a reproducible evaluation suite. Don't pretend to be enterprise-scale. |
| Execution & Demo Clarity (15%) | **Strong UI, incomplete competition package** | Polished three-pane notebook UI, textContent-only rendering, empty-first visit, live trace, trace auto-expanded at top of right column, screenshots, existing demo docs. Missing: final 2–4 min video, competition-ready architecture doc/eval report, fresh incognito rehearsal on the final build. | Architecture doc, evaluation report, final pitch + demo script, README links, record video, incognito E2E check. |

## 3. Strengths (verified in code/tests)

1. **Deterministic evidence gate before any LLM judgment.** `check_citations` / `quote_on_page` normalize text and require a verbatim quote on the cited page; `verify_answer` rejects before calling the judge. `validate_grade` checks rubric count, index validity, duplicates, point bounds and awarded total; `verify_grade` rejects before judging. `verify_questions_batch` skips the LLM for any draft failing deterministic checks.
2. **One-repair policy is real and bounded.** `VERIFY_MAX_ATTEMPTS=2` gives one repair attempt for answers and one repair round for rejected quiz questions; rejected leftovers are withheld. Tests cover repair-then-accept and retry-limit rejection.
3. **Structured contracts everywhere.** `app/contracts.py` defines Pydantic models for answers, citations, quiz drafts, grade drafts, judge verdicts; providers parse and validate with retries on invalid output.
4. **Explicit failure states and friendly errors.** `AppError` codes (`NEEDS_UPLOAD`, `QUIET_VERIFIER`, `RATE_LIMITED`, `QUOTA_EXHAUSTED`, etc.), failed runs persisted with code/message, quota-exhausted path tested, graceful missing-API-key path.
5. **Workspace isolation at the data-access layer.** State, run lookup, page text, study guide and plan operations scope by workspace/course; refresh/reset/stale-cookie behavior is tested.
6. **Upload hardening.** `%PDF` magic check, byte limit, page limit, encrypted/scanned/unreadable handling, per-course document limit, upload rate limit, filename-derived topics fall back to headings or LLM overview.
7. **Safe frontend.** No `innerHTML`/HTML injection sinks in `app/static/app.js`; DOM built with `textContent`; strict UI copy asserted by `tests/test_ui.py`.
8. **Fake provider enables determinism.** `FakeLLMProvider` queue + reservation makes tests deterministic and lets an evaluation suite run offline; demo results are cached across workspaces to avoid burning model quota.
9. **Provider resilience.** Groq retries with backoff, honors retry-after, falls back from `openai/gpt-oss-120b` to `openai/gpt-oss-20b` on persistent rate limiting, and records model/fallback metadata in the trace.
10. **Planner is genuinely deterministic and versioned.** Weakness-weighted allocation, exam-date clamping, transactional plan versions plus `plan_changes` diff and human-readable reason text; planner tests exist.

## 4. Weaknesses and risks (with evidence)

### Architecture / correctness

| # | Finding | Evidence | Impact |
|---|---|---|---|
| A1 | **Traces are action-string logs, not a structured event model.** Events carry `agent, from_agent, action, status, latency_ms, summary, details`; there is no stable event `kind`/phase, no run-level timestamps in the event payload beyond `created_at`, no input/output digest, no attempt/repair counter, no token usage on each event, and orchestration transitions are implicit in call order. Some events report 0.0 ms latency (e.g. replan). | `app/services.py` `_trace`, `_run_execute`, workflow `emit(...)` calls; `tests/test_api.py` only asserts event count/agent names. | Judges reading traces see labels like `draft_answer` but not a machine-checkable lifecycle. Weakens the 35% criterion. |
| A2 | **Verification is whole-answer, not claim-level.** `verify_answer` checks that *some* citations are verbatim on their pages, then asks the LLM judge whether the whole answer is supported. A multi-claim answer can pass with a partially relevant citation; there is no extraction of claims mapped to specific quotes/pages, and no per-claim pass/fail stored. | `app/agents/verifier.py` `verify_answer`; `GroundedAnswer` has one `citations` list. | Trust differentiator is coarser than it looks; harder to demo and to audit. |
| A3 | **Citations are not course-scoped in the verifier.** `quote_on_page` looks up `pages` by `(document_id, page)` only. The model only sees current-course context, but a hallucinated/cross-course doc ID would not be rejected for scope. | `app/agents/verifier.py` `get_page_text`. | Low likelihood, real gap in defense-in-depth. |
| A4 | **Planner per-day rounding can drift from its budget.** `_allocated_minutes` computes a `60 * days` budget with largest-remainder allocation, but `build_schedule` then recomputes `per_day = max(5, round(minutes/days/5)*5)` for every topic every day. Rounding and the 5-minute floor can make the daily total differ from 60, and short/far exam dates are clamped to 1–14 days. | `app/agents/planner.py` `_allocated_minutes`, `build_schedule`. | An expert judge checking the "adaptive plan" math will find it. Fix by allocating day-level minutes that sum exactly to the daily budget and by surfacing the budget in the plan summary. |
| A5 | **No explicit run deadline / cancellation.** LLM provider has per-call timeouts/retries, but a whole workflow (draft + judge + repair) has no wall-clock budget, and a submitted async run cannot be cancelled. Worker pool of 2 can back up under demo traffic. | `app/services.py` `_execute`, `_run_execute`; `app/config.py`; `app/llm/base.py`. | Latency and failure handling under load are partial. |
| A6 | **Missing API key fails open for upload overview?** Ask/quiz/grade/probe reject when `not llm_configured`, but upload's overview generation path is best-effort. This is intentional (uploads still work), yet the resulting UX/error contract is undocumented. | `app/services.py` `_run_execute` guard, `_generate_overview`, `upload_pdf`. | Minor; document the fallback behavior. |
| A7 | **Demo cache is process-local and unbounded.** `_demo_cache` grows without eviction; non-demo results never cache. Runs and trace events also accumulate with no retention. | `app/services.py` `_execute`; `app/db.py` schema. | Long-lived deployment memory/DB growth; fine for a demo, weak for scalability claim. |
| A8 | **Database migration story is implicit.** Schema is `CREATE TABLE IF NOT EXISTS`; the FTS5 migration is a startup check. No `ALTER TABLE` versioning. | `app/db.py`. | Any schema change in this competition pass must be additive and tested on an existing DB file, or it will break the live deployment's disk (if it persists) on restart. |

### Results quality / grading

| # | Finding | Evidence | Impact |
|---|---|---|---|
| G1 | **Grading reliability rests mostly on one LLM judge pass.** Deterministic checks validate arithmetic/rubric/citation shape, not whether a specific rubric criterion earned those points. The judge checks consistency and can trigger one repair; after a second rejection, the grade is rejected (correct) but no partial-credit or manual-review path exists. | `app/agents/verifier.py` `validate_grade`, `verify_grade`; `tests/test_agents.py::test_verifier_grade_arithmetic_and_rejection`. | Honest but explainable; pitch should call it "fail-closed grading", not "perfect grading". |
| G2 | **No calibration or inter-run consistency measurement** for LLM output quality exists in-repo. Existing tests are synthetic with the Fake provider. | `tests/` suite; no `tests/evaluation/`. | No evidence for "measurable reliability" beyond unit/integration tests. |
| G3 | **Quiz repair is per-round, not per-question loops** (by design). Rejected questions after one round are dropped; if fewer than enough survive, the user gets `QUIET_VERIFIER`. | `app/services.py` quiz workflow; `tests/test_agents.py::test_verifier_retry_limit_rejects_batch_questions`. | Good guardrail; must be shown in demo as "we'd rather withhold than show unchecked questions". |

### Security / privacy / operations

| # | Finding | Evidence | Impact |
|---|---|---|---|
| S1 | **No security headers middleware.** No CSP, X-Content-Type-Options, Referrer-Policy, or frame-ancestors set in-app. | `app/main.py` (grep finds none). | Cheap hardening opportunity; also signals production awareness. Must keep inline scripts/styles in the existing template working (the page uses inline JSON/bootstrap data and fonts). |
| S2 | **CSRF relies on SameSite=Lax + JSON bodies.** No token check or Origin validation on state-changing endpoints (`/api/reset`, upload, ask, etc.). | `app/main.py` routes, cookie attributes. | Acceptable for anonymous low-sensitivity workspace, but worth noting; Origin check on mutating routes is cheap. |
| S3 | **Rate limits are per-process in-memory dicts and IP trust depends on `TRUST_PROXY`.** Behind Render, if `TRUST_PROXY` is not set, `client.host` may be the proxy, collapsing per-IP buckets; if set, X-Forwarded-For is trusted blindly from any caller. | `app/main.py` `get_client_ip`; `app/services.py` `check_rate`. | Coarse but acceptable at this scale; document it and avoid claiming DDoS-grade limits. |
| S4 | **Anonymous cookie workspace, no recovery/accounts.** Clearing cookies loses access (data still on server until reset/restart); free Render disk is ephemeral and can be wiped on restart/deploy. | `app/main.py` workspace cookie; `README.md` states ephemeral behavior. | Must be stated in README/limitations and demo script (don't build the video around data surviving a restart). |
| S5 | **No retention/cleanup for old workspaces/uploads/runs.** | `app/db.py`, `app/services.py`. | Privacy and disk-growth concern; low urgency for hackathon, mention as limitation. |
| S6 | **Uploads parse untrusted PDFs with pypdf in-process.** Size/page/magic/encryption guards exist, but parsing is synchronous inside the request (except overview) and has no CPU timeout. | `app/services.py` `upload_pdf`; `app/pdfutil.py`. | Standard prototype risk; limits mitigate. |

### Frontend / demo

| # | Finding | Evidence | Impact |
|---|---|---|---|
| F1 | **Free-tier latency/cold start is the biggest demo risk.** Render spins down after inactivity (first load ~1 min), and model queue can add 20–30 s. | `README.md`; live headers; existing notes. | Video must be recorded on a warm run; live judging needs a clear waiting state and a reliable fallback (demo course, cached demo results). |
| F2 | **Existing docs overlap and make stale claims.** `docs/WRITEUP.md`, `SUBMISSION.md`, `DEMO_SCRIPT.md`, `VIDEO_REHEARSAL.md`, README sections repeat and drift (e.g., "five agents" framing, old numbers). | `docs/` listing; README. | Judges may catch inconsistencies. Consolidate into one authoritative set and link from README. |
| F3 | **Trace card UX could show structured evidence better.** Current timeline shows agent, action, status, latency, summary. Once structured event kinds exist, the UI can label phases and claim checks without clutter (keeping trace card at top of right column, auto-expanded during runs). | `app/static/app.js` trace rendering; `tests/test_ui.py`. | Directly improves Execution & Demo Clarity and makes the 35% work visible. |

## 5. Highest-impact, lowest-risk improvements

Ordered for the judging rubric and constrained by the project rules (no rewrite/framework replacement, preserve stack/UI/providers/policies, no new dependencies without justification).

| Priority | Improvement | Rubric targeted | Why it matters | Complexity / risk |
|---|---|---|---|---|
| **P0-1** | **Structured trace event model**: add stable `kind` (e.g. `run_started`, `retrieval`, `draft`, `verify`, `repair`, `withheld`, `model`, `replan`, `run_finished`), `attempt`, `event_version`, and structured details (sources, citation results, latency, model/fallback, rejection reason). Additive DB column/migration with fallback; update UI labels and tests. | Architecture 35%, Demo 15% | Makes multi-agent orchestration and guardrails inspectable and machine-verifiable. | Medium. Must not break existing trace tests or old DBs. |
| **P0-2** | **Claim-level verification record**: have the answer contract carry `claims`/claim-citation mappings (or derive claim checks deterministically from structured answer sections), verify each claim's quote against its page, store per-claim pass/fail + issue in the trace/result, and keep whole-answer judge as a second gate. Scope citations to the course. | Architecture 35%, Innovation 25% | Turns "we fact-check answers" into auditable evidence, the strongest differentiator. | Medium-high: contract change ripples through prompts, fake provider fixtures, tests, UI. Must preserve withholding semantics. |
| **P0-3** | **Reproducible evaluation suite + report**: `tests/evaluation/` running offline with the Fake provider to measure (a) unsupported answer withholding, (b) citation reject rate on tampered quotes, (c) repair recovery/limit behavior, (d) quiz rejection of bad drafts, (e) grade arithmetic rejection and no-plan-mutation, (f) planner budget invariants, (g) workspace isolation, (h) demo-cache hit avoiding LLM calls; emit a deterministic JSON/Markdown summary. Label clearly as synthetic/deterministic, with separate live notes. | Utility 25%, Architecture 35%, Demo 15% | Provides "measurable reliability" without fabricating model accuracy. | Low-medium; no new deps, reuse pytest + Fake provider. |
| **P0-4** | **Planner correctness hardening**: day-level allocation that sums exactly to (days × 60) after 5-minute granularity and topic floors (or explicit documented budget adjustment), add budget field to plan summary, and tests for 1, 2, 5, 10+ topics and exam-date clamps. | Architecture 35%, Utility 25% | Removes a concrete math flaw an expert judge could find; strengthens adaptive-plan story. | Low-medium. |
| **P0-5** | **Competition package + demo reliability**: `docs/ARCHITECTURE.md` (Mermaid, judging-aligned), `docs/EVALUATION.md`, `docs/COMPETITION_PITCH.md`, `docs/COMPETITION_DEMO_SCRIPT.md`, refreshed README/limitations/attribution/submission checklist; rehearse empty-first → demo → fact-checker → ask → quiz (wrong answer) → grade + plan change → trace timeline → study guide; incognito check on final deployment. | Demo 15%, Utility 25%, Architecture 35% | Missing docs and video are the clearest "incomplete submission" risks. | Low risk, moderate writing/recording effort. |
| **P1-1** | **Operational hardening**: security headers (CSP compatible with existing assets), Origin check on mutating routes, bounded run wall-clock deadline, demo-cache size bound, basic retention on reset, document `TRUST_PROXY` behavior. | Utility/Scalability 25%, Architecture 35% | Signals production awareness without changing the product. | Low-medium; header/CSP can break inline scripts if done carelessly — test with browser E2E. |
| **P1-2** | **Grading traceability polish**: record rubric check outcomes and judge issues in grade result/trace; keep fail-closed behavior; tests for judge rejection and repair path. | Architecture 35%, Utility 25% | Makes grading reliability inspectable, not just asserted. | Low-medium. |
| **P2** | **UI/UX refinements for structured trace and claim evidence** (compact badges, no clutter, preserve design rules: pink only single main action, Press Start 2P once, textContent-only). | Demo 15% | Presentation polish. | Medium. |
| **P2** | **README screenshots/refresh and final attribution table** (verify every dependency/model/API is credited). | Eligibility E6, Demo 15% | Compliance hygiene. | Low. |

## 6. Things explicitly *not* worth doing (for this submission)

- Replacing FastAPI/SQLite/vanilla frontend with a framework, queue, vector DB, or agent framework — violates constraints, adds risk, and would not be provable in the time left.
- Adding OCR/embeddings/accounts — new dependencies and scope creep; better documented as roadmap/limitations.
- Inflating benchmarks, inventing live-model accuracy numbers, or presenting synthetic Fake-provider results as Groq/Gemini accuracy — violates integrity rules.
- Rewriting Git history or moving the existing `v1.0-submission` tag — explicitly forbidden; eligibility ambiguity must be disclosed, not hidden.

## 7. Implementation phases — status

Phases A–D were completed on `competition/zyrelyx`; through `a7adb01` they are pushed/deployed (2026-12-26), while local `508bed2`/`49da1d5` and audit docs await explicit push/deploy approval. Phase E also still needs video/Devpost/entrant eligibility actions. No tag move or history rewrite has been done.

1. **Phase A — Trust core (P0-1, P0-2, P0-4) — DONE (`7ce9b1e`):** structured trace schema (`kind`, `attempt`, `event_version`) + additive migrations + workflow instrumentation; claim-level verification and course-scoped citations; exact 60-minute per-day planner budget. Verified by unit/integration tests, ruff, `node --check`.
2. **Phase B — Evidence (P0-3) — DONE (`57a7040`):** `tests/evaluation/` (8 scenarios, 36 checks) + deterministic JSON/Markdown report + [EVALUATION.md](EVALUATION.md). Reproducible offline; results labeled synthetic.
3. **Phase C — Hardening (P1-1, P1-2) — DONE (`fd860e6`):** security headers/CSP + Origin check on mutating requests, wall-clock `RUN_DEADLINE_S` fail-closed deadline, bounded LRU demo cache, grade traceability persisted in `answers.verification_json`, judge-rejected grades withheld. Verified by 84 passing tests, local Playwright browser smoke (empty-first, demo, probe, ask, quiz/grade, reset, mobile), and curl security/Origin checks.
4. **Phase D — Competition package (P0-5) — DONE in [ARCHITECTURE.md](ARCHITECTURE.md), [COMPETITION_PITCH.md](COMPETITION_PITCH.md), [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md), [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md), and refreshed [README](../README.md):** Mermaid architecture, pitch, final demo script, README links/attribution/limitations, submission checklist, archived stale docs. Gate: links and claims cross-checked against code/tests.
5. **Phase E — Final verification + (only with explicit approval) push/deploy/video/Devpost — PENDING:** tracked item-by-item in [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md).

Residual limitations that remain by design or scope: no user-triggered run cancellation, no retention cleanup job, no accounts/payments, keyword-only retrieval, no OCR, single-process limits (documented in [ARCHITECTURE.md](ARCHITECTURE.md) §11). Eligibility and original-build-window questions remain entrant actions (see [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md) §2 and §7).

No push, deploy, tag move, or history rewrite will be done without explicit approval.
