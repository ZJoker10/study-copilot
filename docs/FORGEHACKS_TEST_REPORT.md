# ForgeHacks December 2026 — Test Report

**Executed:** 2026-12-26  
**Provider for automated tests:** `FakeLLMProvider` (offline, deterministic, synthetic)  
**Python:** 3.12.3 in `.venv`  
**Test framework:** pytest 9.2.0  
**Commands run from repository root with `env -u PYTHONPATH`** (the host has a system ROS 2 `PYTHONPATH` that injects unrelated pytest plugins).

## Headline Results

| Gate | Command | Result |
|---|---|---|
| **pytest** | `env -u PYTHONPATH .venv/bin/python -m pytest` | **101 passed**, 0 failed, 1 unrelated upstream warning (`StarletteDeprecationWarning` from `fastapi.testclient`) |
| **Deterministic evaluation** | `env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation` | **36 / 36 checks across 8 scenarios** |
| **Python lint** | `.venv/bin/ruff check .` | **All checks passed** |
| **JavaScript syntax** | `node --check app/static/app.js` | Exit 0 |
| **Browser capture / E2E smoke** | `/usr/bin/python3 scripts/capture_forgehacks_screenshots.py` against `scripts/dev_demo_server.py` | **11 screenshots captured**, `console/page errors: []` |

> Note: `pyproject.toml` already sets `-q` in `addopts`; appending `-q` on the command line (`-qq`) suppresses the final summary line. The suite still exits 0 and prints 101 dots. Use plain `pytest` to see the `101 passed` summary.

## pytest Breakdown (101 tests)

| File | Tests | Focus |
|---|---:|---|
| `tests/test_agents.py` | 13 | Retrieval, quiz generation/repair, verifier gates (quotes, claims, rubric arithmetic, judge), planner allocation |
| `tests/test_api.py` | 21 | FastAPI route contracts, request validation, uploads, citations/source pages, export, error mapping, async runs |
| `tests/test_core.py` | 23 | Contracts, migrations, FTS retrieval, Groq/Gemini provider retry/429/malformed-output behavior, Gemini header key handling, verdict validators |
| `tests/test_demo_course.py` | 2 | Demo seed loading, workspace activation, topic derivation |
| `tests/test_groq.py` | 19 | Provider selection, fallback/error classification, schema/output-budget handling |
| `tests/test_hardening.py` | 16 | Security headers/CSP, Origin checks, run deadline (sync + async), bounded LRU demo cache, grade verification persistence, rejected-grade non-mutation, quiz workspace scoping/repair re-judge, atomic rollback + idempotency, safe `/health` build id, **malformed/non-object JSON 400**, **active-settings length limits** |
| `tests/test_health.py` | 1 | Health endpoint and headers |
| `tests/test_retrieval.py` | 3 | FTS5 BM25 keyword search, chunk search, source context building |
| `tests/test_ui.py` | 1 (many assertions) | Static UI truthfulness and EMBER/INFERNO invariants |
| `tests/evaluation/test_evaluation_suite.py` | 2 | Evaluation wrapper and deterministic report reproduction |

### `tests/test_ui.py` — EMBER/INFERNO & truthfulness assertions

- **Preserved functional IDs/data attributes:** `course-select`, `needs-upload`, `empty-state`, `trace-toggle`, `chat-probe-shortcut`, `cite-preview`, `guide-download`, `upload-feedback`, `course-feedback`, `empty-upload-btn`, `empty-demo-btn`, etc.
- **Preserved truthfulness copy:** `GRADE VERIFIED`, `This checks the grading, not whether your answer was right.`, `I couldn't confirm this from your notes`, `How to rephrase`, `What was missing`, `Where to read`, `Show full timeline`, `Verified score`, `Retake this quiz`, `Review each question`, `Only grades confirmed by the fact-checker are saved and counted.`
- **API endpoints in `app.js`:** `/api/ask?async=1`, `/api/quiz?async=1`, `/api/grade?async=1`, `/api/probe?async=1`, `/api/export/study-guide.pdf`; no `innerHTML`.
- **Old Y2K palette absent:** `#E2E8F0`, `#FFFFFF`, `#1D2140`, `#FF47A3`, `#00D4FF`, `#16875A`, `#C4342D` are not in CSS.
- **EMBER/INFERNO palette present:** `#ff6b35` (molten orange), `#ff5252` (hot coral), `#e63946` (restrained red), `#48bb78` (verified warm green), `#fbbf24` (pending amber), `#7a7a7a` (muted warm-grey), `#f0f0f0` (warm off-white ink), `#4a5568` (agent charcoal), `#e53e3e` (agent restrained red), `#f6ad55` (agent bright amber).
- **Theme details:** `[data-theme="dark"]` selector, `prefers-reduced-motion` rule, exactly one `Press Start 2P` usage (app name), no `border: 2px`, no `win-controls`.
- **Header/identity updates:** `STUDY COPILOT` wordmark, `Evidence-gated exam prep`, favicon link, single `primary-btn` on the first-visit screen.
- **Layout ordering:** "How this was checked" remains the first card in the right-hand Study tools column.

## Deterministic Evaluation (36/36 checks, 8 scenarios)

Run against the real `Service`, SQLite schema, verifier, and planner with an offline `FakeLLMProvider`. Reports are emitted to `tests/evaluation/latest_report.json` and `tests/evaluation/latest_report.md` and reproduce when re-run.

Scenarios cover:

- Fabricated or altered quotes are withheld; judge is not called after a deterministic reject; not-answerable and out-of-scope answers are withheld.
- Claim-to-citation mapping and quote-on-page / course-scope tamper rejection.
- Workspace data isolation (state, pages, runs).
- Fail-closed grading with rubric arithmetic and plan-change traceability: arithmetic mismatch rejects without calling the judge; judge rejection after one repair withholds the grade; rejected grade does not mutate mastery, plan, or answers; verified grade is saved and replans; partial unique-index idempotency.
- Planner daily budget sums exactly to 60 minutes and is deterministic for 1, 2, 5, 10, and 14 topics.
- Quiz draft repair: rejected drafts get one repair attempt and are re-judged as full questions.
- Course summary checks: quote presence, length, and active-course scope.

**Scope caveat:** this evaluation measures guardrail and workflow invariants with synthetic responses. It is **not** a measurement of live-model accuracy, hallucination rate, or latency.

## Fixes Verified in This Pass

| Fix | Regression test |
|---|---|
| Malformed or non-object JSON returns HTTP 400 `BAD_JSON` on all JSON endpoints (previously an unhandled 500) | `test_malformed_or_non_object_json_bodies_return_400` |
| Question/answer length limits read the active `Settings` object (same `_current_settings` helper now used for the upload cap, client-IP proxy trust, and cookie-secure checks; upload ceiling covered by `test_default_upload_limit_allows_pdfs_larger_than_10mb`) | `test_question_and_answer_length_limits_follow_active_settings` |
| Gemini API key sent via `x-goog-api-key` header rather than URL query string | `test_gemini_api_key_is_sent_in_header_not_url` |
| `index.html`: stray `</div>` closing `#trace-toggle` button fixed to `</button>`; favicon + theme-color added | Static HTML / browser render (no console errors) |
| `index.html`: lingering old-theme `SYSTEM_SCAN.EXE` heading replaced with **Evidence Gate probe**; `tests/test_ui.py` asserts the new label and absence of the old one; `app.js` comment updated from pink to molten orange (no functional JS change) | `tests/test_ui.py`; all 11 screenshots recaptured after the fix |

## Browser / Visual Verification

Performed with headless Chromium via Python Playwright (`playwright 1.66.1` + bundled Chromium) against the real FastAPI app served by the development-only `scripts/dev_demo_server.py` (which wraps the production app and swaps in a deterministic `DemoLLM` returning grounded responses derived from the demo bundle). Production behavior and the production LLM provider are unchanged.

Flow exercised on a fresh data directory:

1. Landing / empty workspace (`1440×900`).
2. Load demo course → workspace with four lecture PDFs.
3. Ask "What is the time complexity of merge sort?" → grounded answer with citations; hover citation preview.
4. Click citation → source page modal with verbatim quote highlighted.
5. Fact-checker probe → **REJECTED** stamp and contradiction explanation.
6. Generate 2-question quiz → answer Q1 correctly → **GRADE VERIFIED**; answer Q2 incorrectly → **GRADE NOT VERIFIED** (not saved).
7. Quiz summary counts only the verified grade.
8. Expand verification trace timeline.
9. Adaptive study plan updated after the verified grade.
10. Mobile landing at `390×844`.

All 11 screenshots are real renders, recaptured on 2026-12-26 after the final `Evidence Gate probe` label fix (the only UI change in the final audit pass), and are stored in `docs/evidence/forgehacks/`:

`landing-screenshot.png`, `workspace-screenshot.png`, `answer-citation.png`, `citation-highlight-modal.png`, `evidence-gate-rejection.png`, `quiz-grade-verified.png`, `quiz-grade-rejected.png`, `quiz-summary.png`, `verification-trace.png`, `study-plan.png`, `mobile-landing.png`.

Additionally, `docs/evidence/forgehacks/forgehacks-identity.svg` is the source identity artwork (wordmark, emblem, verification chips) and `forgehacks-thumbnail.png` is its `1200×630` render.

**Browser console/page errors:** none (`console/page errors: []`).

**Limitations:** Chromium only; no Firefox/Safari run. The browser smoke flow uses the deterministic demo LLM; live Groq/Gemini calls are covered by unit tests with mocked HTTP transports, not by a live-API run in this session. A single local smoke attempt with `LLM_PROVIDER=groq` on 2026-12-26 returned a failed run with `LLM_UNAVAILABLE`, so live Groq was not verified as available/reliable from this environment; the deterministic demo server is the recording path (see [FORGEHACKS_DEMO_SCRIPT.md](FORGEHACKS_DEMO_SCRIPT.md)).

## Verdict

- **101 pytest tests pass** (baseline was 98; +2 hardening regression tests, +1 Gemini key-header test).
- **36/36 deterministic evaluation checks pass.**
- **Ruff clean, JS syntax clean, all 11 screenshots captured with zero console errors.**

**Status:** ✅ ALL AUTOMATED GATES PASSED
