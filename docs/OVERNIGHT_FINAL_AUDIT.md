# Study Copilot — Overnight Final Audit (2026-12-26)

**Repository:** `/home/zeyad/study-copilot` · <https://github.com/ZJoker10/study-copilot> (MIT)  
**Live app:** <https://study-copilot-xd5s.onrender.com/>  
**Event:** Zyrelyx Global AI Hackathon — <https://zyrelyx-global-ai-hackathon.devpost.com/rules>  
**Deadline:** 2026-12-31 20:45 IST / 15:15 UTC / 10:15 EST  
**Audited code state:** `competition/zyrelyx` at code commit `381c800fd2370552d4507a07accc615645ff89fa`, plus the documentation commit containing this report.  
**Release state:** code commit `381c800` pushed fast-forward to `origin/competition/zyrelyx` and `origin/main`; the first documentation commit `a4659e4` was pushed on top. Live Render deployment of code build `381c800` was **verified separately** at 2026-12-26 00:22:11 UTC via `/health` reporting `build: 381c800fd2370552d4507a07accc615645ff89fa` (read-only checks only; no live LLM E2E on `381c800`).

This report supersedes `docs/FINAL_SUBMISSION_AUDIT.md` where they differ. It separates local evidence, Fake-provider evidence, live observations, unresolved entrant actions, and unverified live-LLM behavior. No live model, deployment, upload, or organizer contact was fabricated.

---

## A. Executive verdict and honest score

**Verdict: CONDITIONAL GO for submission, with explicit remaining conditions.**

- **Code and local evidence: GO for a hackathon prototype.** The required correctness, atomicity, idempotency, error-sanitization, trace, build-identifier, and UI-truthfulness fixes are implemented with regression tests. Local gates: **98 passed** (`pytest`), Ruff clean, JS syntax clean, **36/36 synthetic evaluation checks** byte-identical to committed reports, and a **real-lecture-PDF Playwright E2E** passed with a source-driven Fake provider.
- **Live deployment: VERIFIED for code commit `381c800` (read-only checks).** Earlier `/health` probes at 00:19:30 and 00:20:29 UTC returned no `build` field, but the probe at **00:22:11 UTC** returned HTTP 200 `{"status":"ok","version":"1.0.0","build":"381c800fd2370552d4507a07accc615645ff89fa"}`, and `/healthz` matched at 00:22:20 UTC. `/` returned HTTP 200, `/static/app.js` contained the new `Cited quotes checked verbatim` and `cached demo result` strings, and a fresh-cookie `/api/state` returned `empty: true` with `max_upload_bytes: 52428800`. No live LLM call or write was made, so a full live-Groq E2E on `381c800` remains unverified.
- **Submission package: NOT READY YET (entrant actions required).** No live-Groq walkthrough video has been uploaded/published; no Devpost submission exists; eligibility/original-build-window questions remain unresolved.

**Honest scores (not inflated):**

| Dimension | Score | Rationale |
|---|---:|---|
| Technical code / hardening | **8.2 / 10** | Strong local tests, atomic grade+mastery+replan transaction, optional idempotent submission replay, full-gate quiz repair, sanitized errors, safe build ID, truthful UI/traces. Still a single-process prototype with keyword-only retrieval, ephemeral Render disk, free-tier rate limits, and verifier limits. |
| Submission readiness | **7.0 / 10** | Code is pushed, CI passed, and Render build `381c800` is verified via `/health` plus read-only static/empty-state checks. Still missing: fresh live-Groq E2E on `381c800`, verified model disclosure, final walkthrough upload, Devpost submission, and eligibility confirmation. |
| **Overall honest score** | **8.0 / 10** | Conditional GO; not a 9/10 submission until live-LLM verification, video, eligibility, and Devpost completion are verified. |

---

## B. Git and release state

| Ref | State | Notes |
|---|---|---|
| `competition/zyrelyx` (local & `origin`) | `a4659e4` (docs) on top of code `381c800` | Code fix commit pushed fast-forward from `dad06d6`; docs commit pushed fast-forward on top; a later status-correction commit follows |
| `origin/main` | `a4659e4` (docs) on top of code `381c800` | Pushed fast-forward via `HEAD:main`; **local `main` was left untouched at `8a92a46`** (no reset/sync rewrite) |
| local `main` | `8a92a46` | Pre-competition branch, not modified |
| tag `v1.0-submission` | `8a92a46` | Not moved, deleted, or replaced |
| tag `backup-before-final` | `4895e79` | Unchanged |
| other branches | `feat/notebook-studio`, `final-submission`, `y2k-design` | Unchanged |

- **Preservation:** no force-push, no rebase, no history rewrite, no tag mutation, no reset of local `main`.
- **Push decision:** justified by final local release checks (98 tests, Ruff, JS syntax, byte-identical eval, real-PDF Fake-provider browser E2E, clean diff). Pushed only fast-forward to `competition/zyrelyx` and `main`.
- **CI:** GitHub Actions run `51869864943` for `381c800` on `main` completed with conclusion **success** (`https://github.com/ZJoker10/study-copilot/actions/runs/51869864943`). Prior run for `dad06d6` also succeeded. Documentation run `51870211313` for `a4659e4` also completed with conclusion **success** (`https://github.com/ZJoker10/study-copilot/actions/runs/51870211313`); the final status-correction docs commit has its own run after push.
- **Render deployment:** not triggered manually. Read-only `/health` at 00:19:30 UTC and 00:20:29 UTC returned HTTP 200 with no `build` field, but at **00:22:11 UTC** `/health` returned `{"status":"ok","version":"1.0.0","build":"381c800fd2370552d4507a07accc615645ff89fa"}`. Root `/` returned HTTP 200, `/healthz` returned the same build id, `/static/app.js` contains `Cited quotes checked verbatim` and `cached demo result`, and fresh-cookie `/api/state` returned `empty: true` with `max_upload_bytes: 52428800`. This verifies deployment of code `381c800`; no manual deploy or Render env change was performed, and no live LLM E2E was rerun.
- **Live model configuration:** earlier live probes observed `primary_model: openai/gpt-oss-20b` while `render.yaml` declares `openai/gpt-oss-120b`; Render environment was not inspected. Disclose or verify before submission.

---

## C. Fixes implemented in `381c800`

1. **Quiz repair now uses the full question gate** — `app/services.py`
   - Replaced answer-only re-verification of repaired drafts with `verifier.verify_questions_batch([repaired], ...)`, so a repaired question is re-checked for verbatim citations **and** prompt/rubric support by the same judge gate as the first pass.
   - Repair trace records `issues`, `verified`, `verdict`, `attempt=2`.
   - Regression tests in `tests/test_hardening.py` use `BatchJudgeVerdict` and add a rejection case where a repaired draft fails the question-level judge and is excluded.

2. **Atomic, idempotent, fail-safe grade persistence** — `app/services.py`, `app/agents/planner.py`, `app/db.py`, `app/main.py`, `app/static/app.js`
   - `planner.build_schedule(..., conn=...)` can read uncommitted mastery on the caller's connection; `planner.replan(..., conn=...)` participates in an existing transaction without nested `BEGIN/COMMIT/CLOSE`, or owns its own `BEGIN IMMEDIATE` when called directly.
   - `Service.grade` writes the mastery upsert, the plan version + plan change via `replan(conn=write_conn)`, the saved answer, and the serialized result (`result_json`) in **one `BEGIN IMMEDIATE` transaction**. Any replan/insert failure rolls back all of it.
   - Optional `submission_id` (body) or `Idempotency-Key` header (1–128 chars) is validated by `/api/grade`; `answers` gains nullable `submission_key` and `result_json` columns plus a partial unique index on `(question_id, submission_key)` with migration for existing databases.
   - Replays are checked before any LLM call and re-checked inside the write transaction; a duplicate returns the stored verified result with `duplicate: true`, emits `reuse_grade`, performs no new model call/mastery update/plan change.
   - The UI generates a random submission ID per question attempt and shows a clear duplicate-replay notice instead of counting it again.
   - Tests: replan failure rolls back answer/mastery/plan and returns sanitized 500; same-key retry succeeds fresh after rollback and replays idempotently after success; different keys create separate attempts; retry after run-finalization failure doesn't double-count.

3. **No failure after committed durable side effects** — `app/services.py`
   - Removed the post-work `check_deadline()` call in `_run_execute`; post-commit events (`replan`, `model_used`, idempotent reuse) use `enforce_deadline=False` while pre-commit `finish_event` still enforces the run deadline.
   - A committed grade/plan is not turned into a “failed run” by late bookkeeping, and retry with the same submission key is safe.

4. **Sanitized unexpected exceptions** — `app/services.py`
   - Unexpected exceptions are logged server-side with `logger.exception(...)`; the persisted `runs.error_message` and API 500 response return only `"An internal error occurred."` — no file paths, URLs, keys, or raw content leakage.
   - Test injects a replan exception containing `/home/zeyad/...key=SHOULD_NOT_LEAK` and asserts it appears in neither response nor persisted run record.

5. **Safe build identifier on `/health` and `/healthz`** — `app/config.py`, `app/main.py`
   - `BUILD_COMMIT` reads `RENDER_GIT_COMMIT`, `GIT_COMMIT`, or `BUILD_COMMIT`; `/health` returns a sanitized `build` value (`[A-Za-z0-9._-]`, max 64 chars, fallback `unknown`) so Render commit identity can be verified without leaking environment text.
   - Tests cover normal commit ID, dirty input sanitization, and absence of env/path leakage.

6. **Truthful UI, traces, and reload state** — `app/static/app.js`, `app/templates/index.html`, `app/services.py`
   - Summary badge now says **“Cited quotes checked verbatim”** with a tooltip explaining summary text is model-written; removes the over-claimed semantic “Checked against your sources”.
   - Retake copy now states retaking reuses the same verified questions and each new grade is saved as another mastery attempt; earlier saved attempts are not deleted; only the on-screen summary resets.
   - Shows a **“Fewer questions than requested”** notice when verified survivors are fewer than requested (quiz response adds `requested_count`).
   - Cached demo answers render a labelled **cached demo result** trace with **no fresh model/verifier call** and no fabricated fresh run.
   - `/api/state` exposes the **latest** quiz only (`quiz_id`, `quiz_requested_count`, `questions` from that quiz); after reload the UI restores that quiz with an explicit “earlier in-page results are not shown; answering again saves a new attempt” notice.
   - Composer loading copy no longer promises 20–40 seconds; it says free-tier calls can take a minute or more when busy while cached demo answers return immediately.
   - UI copy/trace assertions updated in `tests/test_ui.py`.

---

## D. Real test evidence (local, reproducible)

All commands run from `/home/zeyad/study-copilot` with `env -u PYTHONPATH` (so ROS 2 inherited pytest plugins are not loaded).

| Check | Result | Evidence / scope |
|---|---|---|
| `env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts="" -p no:cacheprovider -q` | **98 passed**, 1 warning (14.90 s) | Upstream Starlette/FastAPI TestClient deprecation warning only |
| `env -u PYTHONPATH .venv/bin/ruff check --no-cache .` | **All checks passed!** | Clean |
| `node --check app/static/app.js` | exit 0 | Clean |
| `env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation --json-out /tmp/opencode/eval_final.json --markdown-out /tmp/opencode/eval_final.md` | **36/36 across 8 scenarios**; JSON/MD byte-identical to `tests/evaluation/latest_report.*` | Deterministic synthetic `FakeLLMProvider` guardrail checks; **not live-model accuracy** |
| `git diff --check` before commit | Clean | No whitespace errors |

### Real lecture PDF browser E2E (Fake provider, local)

Scripts: `.tmp/real_e2e_server.py` and `.tmp/real_lecture_e2e.js` (untracked local test harness). Server used `FakeLLMProvider` with a dynamic responder that derives answers/questions/citations from the **actual retrieved source excerpts**; no live LLM calls. Real lecture PDFs from `/home/zeyad/Desktop/ML_Exam_Prep/lectures/` were processed locally only; nothing was uploaded externally.

Result: **`REAL_LECTURE_E2E_OK`** on headless Chromium 1440×1000:

- Empty-first start (no demo auto-load).
- Uploaded real `L07_linear_classifiers.pdf` through the UI: created course `L07 linear classifiers`, 2 pages extracted, verified summary ready, summary badge `Cited quotes checked verbatim`.
- Asked `What do linear classifiers learn?`: verified answer rendered with citation `[1] L07_linear_classifiers.pdf, p. 1`; clicking citation opened source page 1 of 2 with 1 highlighted verbatim mark.
- Repeated the question on the uploaded course: fresh run tracked (`Checked · 6 steps · all checks passed`), **not** a demo cache hit.
- Generated 2-question quiz, graded both: `Question 1 of 2`, each grade `GRADE VERIFIED` 3/3, plan updated to v2, final summary `6 / 6`, retake disclosure present.
- Reloaded: quiz restored from `/api/state` with honest restore notice and `Question 1 of 2` progress.
- Uploaded second real lecture `L12_ann.pdf` into the same course: 2 document cards persisted.
- Mobile 390×844 same-workspace check: tabs visible, Study tools pane reachable.
- Separate fresh demo workspace: first ask fresh, second identical ask returned cached demo result labelled `Checked · cached demo result (no fresh model or verifier call)` with `Cached demo answer reused`.
- No console errors, page errors, failed requests, or HTTP ≥400 responses.
- Screenshots captured at `/tmp/opencode/real_e2e_shots/` (local only).

**Scope caveat:** this validates upload, extraction, FTS retrieval, quote checks, quiz/grade persistence, replan, reload restore, cached labeling, mobile layout, and UI truthfulness using deterministic Fake outputs. It is **not** live Groq quality or latency evidence.

### Live deployment read-only verification of `381c800` (Dec 26, 2026, 00:22 UTC)

- `GET /health` at 00:22:11 UTC → HTTP 200 `{"status":"ok","version":"1.0.0","build":"381c800fd2370552d4507a07accc615645ff89fa"}`; `GET /healthz` at 00:22:20 UTC → same build id.
- `GET /` → HTTP 200 (16,542 bytes); `/static/app.js` contains `Cited quotes checked verbatim` (1 match) and `cached demo result` (2 matches), confirming the new UI copy is served.
- Fresh cookie `GET /api/state` → HTTP 200 `{"empty":true, ..., "needs_upload":true, "limits":{"max_upload_bytes":52428800,"max_pdf_pages":100,"max_docs_per_course":5}}`; no LLM call or write occurred.
- **Not performed:** live Groq ask/quiz/grade/probe E2E on `381c800` (quota conservation), full incognito browser walkthrough, Render env/dashboard inspection, or model-config verification. Do not claim those as done.

---

## E. Remaining issues and prototype limitations

**Release / verification gaps**

- Render deployment of code `381c800` is verified via `/health` build id and read-only static/empty-state checks, but **no live-Groq E2E was rerun on `381c800`**. Run one fresh incognito live E2E (at minimum demo probe + one grounded ask, or the full flow) and record date/result/model before submission. GitHub Actions for `381c800` passed (run 51869864943); verify the final docs-only commits' CI runs after push.
- Live model mismatch (`openai/gpt-oss-20b` observed earlier vs `render.yaml` `openai/gpt-oss-120b`) is not inspected in Render env. Do not change Render env without explicit approval; verify/disclose actual model.
- No live Groq calls were repeated on `381c800` to conserve free-tier quota; previous local real-Groq observations on `49da1d5` remain historical (2-question quiz 3.2 s; 4-question quiz 61.9 s with 2 survivors; grade→plan ~43 s due 429 waits; probe+ask 4.46 s).
- Free-tier limits (observed 8,000 TPM / 100 RPD) still cause multi-call workflows to wait through 429s, can return fewer questions than requested, and can end in `QUOTA_EXCEEDED` if retries exhaust.
- Semantic verifier quality is model-dependent: the judge can over-reject a valid repaired question, and grades are fail-closed mechanical + judge checks, not human-equivalent grading.
- Course summary verification is deterministic quote-presence/length/scope only (no semantic judge); the UI now labels this accurately.

**Deliberately retained prototype limits (documented, not hidden)**

- Render free-tier disk is ephemeral; SQLite DB/uploads/workspaces are wiped on restart/redeploy. Anonymous cookie workspaces; no accounts/teams/payments/retention cleanup.
- Keyword-only FTS5 retrieval (no embeddings/vector DB), no OCR (scanned PDFs rejected), PDF parsing in-process without a CPU timeout.
- Single-process worker pool (`MAX_WORKERS=2`), process-local rate limits and demo cache; SQLite `BEGIN IMMEDIATE` serializes grade writes; no user-triggered cancel endpoint.
- `TRUST_PROXY=true` trusts the first `X-Forwarded-For` value (IP rate limit spoofable; workspace limits remain).
- Optional Gemini provider puts API key in URL query string (`x-goog-api-key`) and has known latency/usage parsing oddities; not the default provider.
- Malformed JSON to JSON endpoints can still surface a generic 500; `/api/courses` echoes raw `exam_date` input while storing normalized prefix; `/api/reset` clears the process-wide demo cache and is not separately rate-limited.
- Idempotency is optional client-provided (`submission_id` / `Idempotency-Key`); clients that omit it are not deduplicated across retries. Dedup scope is `(question_id, submission_key)`; a new key intentionally creates a new mastery attempt.

**Entrant / eligibility gaps**

- Legal age of majority, student-only eligibility (rules page vs overview ambiguity), country/territory, individual-vs-team/one-entry, and original-build-window/prior-hackathon history are not provable from the repo and remain unresolved. **No organizer email has been sent**; no organizer approval is claimed.
- No walkthrough video has been uploaded/published; no Devpost submission or confirmation exists.

**Organizer eligibility clarification draft (NOT SENT — for entrant review and approval before sending to `zyrelyx@gmail.com`):**

> **Subject:** Eligibility and original-build clarification — Study Copilot, Zyrelyx Global AI Hackathon
>
> Hello Zyrelyx organizers,
>
> I am preparing a submission for the Zyrelyx Global AI Hackathon and want to confirm eligibility before submitting. Could you please clarify:
>
> 1. **Student status:** The overview says the hackathon is for students, while the rules page does not mention student status. Does an independent builder who is not currently enrolled need to be a student to enter, or may non-student individuals participate?
> 2. **Original build window / prior history:** The rules require core application code, prompts, and creative assets to be built during the submission window (Dec 1–31, 2026). My public repository shows commits dated Dec 24–26, 2026, but the project also had earlier prototype/demo history. If I disclose any pre-Dec-1 prototype ideas or prior demo history, would that affect eligibility, provided the submitted implementation was built during the window? What level of disclosure do you recommend?
> 3. **Prior submissions / one entry:** If an earlier version of this project was demonstrated publicly or submitted to another event, does that conflict with the one-entry or original-build rules? Please let me know whether I should disclose it in the Devpost submission.
> 4. **Attribution:** Is a README dependency/model table plus the Devpost "Built With" list sufficient for the third-party attribution requirement?
>
> Thank you for your help.
>
> [Entrant name]
> [Repository link / Devpost profile]

- **Status:** draft only; **not sent**. If the entrant sends it, keep the full written reply and do not submit eligibility claims without it (or explicitly accept the unresolved risk without fabricating approval).

---

## F. Screen recording status

- **Local genuine recording produced:** `/home/zeyad/Desktop/study-copilot-local-demo.mp4` (outside repo; **not uploaded, published, or committed**).
- **How produced:** Playwright `recordVideo` on the local app with the source-driven Fake provider, interacting with the real `L07_linear_classifiers.pdf`: upload → verified summary/sources → grounded ask → open highlighted citation page → generate 2-question quiz → grade two answers with plan v2 → finish summary → reload restored quiz.
- **Honesty label:** a visible top banner in the video says `LOCAL DEMO · Fake provider (deterministic source-driven responses; no live LLM calls) · real lecture PDF L07`. No response was faked; the banner prevents mistaking Fake output for live Groq.
- **Verified playback file:** `ffprobe` reports H.264 (`yuv420p`), 1440×1000, 25 fps, **22.08 s**, ~1.3 MB (`/tmp/opencode/demo_recording/page@1695...webm` source is 7.7 MB VP9). Extracted frames at 3 s and 14 s were inspected and show the labeled UI, upload summary, and verified grade state.
- **What this is / is not:** this is a genuine local technical preview, **not** the required final 2–4 minute live walkthrough. The required competition video still needs to be recorded on a verified deployed build (likely with live Groq), uploaded as Public/Unlisted after explicit approval, verified logged out, and added to Devpost.

---

## G. Submission readiness checklist

| Item | Status | Evidence / next action |
|---|---|---|
| Working app + clean repo | **Met locally** | `381c800` + docs; 98 tests, Ruff, JS check, eval reproducible |
| Pushed source | **Met** | `origin/competition/zyrelyx` and `origin/main` fast-forwarded to `381c800` + docs commits |
| Deployment of pushed commit | **Met (read-only verification)** | `/health` and `/healthz` reported build `381c800fd...` at 00:22 UTC; root 200; app.js new labels; `/api/state` empty-first 50 MB limit. Full live-Groq E2E on `381c800` still pending |
| Live model config disclosed | **Open** | Verify Render model/env or disclose observed `openai/gpt-oss-20b` vs manifest 120b; live E2E on `381c800` not rerun |
| Architecture/setup docs | **Met** | README, `docs/ARCHITECTURE.md`, this audit, checklist, pitch |
| Public/Unlisted 2–4 min walkthrough | **Not met** | Local labeled Fake preview exists only; record live deployment video, upload with approval, verify logged-out playback |
| Devpost submission before deadline | **Not met** | Fill fields using `docs/SUBMISSION_CHECKLIST.md` / `docs/COMPETITION_PITCH.md`; avoid synthetic-as-live claims; save confirmation |
| Eligibility & prior-history clarification | **Open** | Entrant must confirm or email `zyrelyx@gmail.com` and keep written reply; no message sent |
| Key rotation/hygiene & no secrets | **Met in tracked files** | `.env` untouched/ignored; `/health` exposes safe build ID only |

**Release conclusion:** the repository contains a substantially stronger, honest, tested release; code is pushed, CI passed, and Render deployment of `381c800` is verified via `/health` and read-only checks. Submission remains **CONDITIONAL GO** pending a fresh live-LLM E2E/model check on `381c800`, final live walkthrough, eligibility confirmation, and Devpost completion.

---

## H. Limitations, disclosure, and next actions

**What is proven:** local correctness/regression behavior under deterministic Fake LLM outputs against real SQLite/planner/verifier/UI code; real lecture PDF ingestion/retrieval/quote-highlighting in a real browser; byte-reproducible synthetic guardrail evaluation; atomic rollback/idempotency/failure-injection tests; safe error/build-ID behavior; video file integrity; Render serving code build `381c800` with the expected health build id, new static UI labels, and empty-first state/upload limit (read-only checks).

**What is not proven:** live-model accuracy or judge quality on `381c800`, live Groq E2E behavior on `381c800`, live model config (observed earlier `openai/gpt-oss-20b` vs `render.yaml` `120b`), Render production stability under live workflows on `381c800`, free-tier latency/quota behavior on the new commit, cold-start UX on the new build; human-equivalent grading; semantic entailment of course summaries.

**Next actions (in order):**

1. Check GitHub Actions runs for the final docs-only commits (the `381c800` code run already passed); if red, fix forward (no history rewrite) and re-run checks.
2. Run one fresh incognito live E2E on deployed build `381c800` (demo fact-checker probe and grounded ask at minimum, full flow if quota allows) and record the actual model used; do not rerun repeated live calls unnecessarily.
3. Confirm eligibility/build-window with the organizer if needed; keep written replies.
4. Record the final 2–4 minute live walkthrough on the verified deployment (use 2-question quiz path, allow for 429 waits), upload Public/Unlisted only after approval, verify logged-out playback.
5. Complete and submit Devpost fields honestly, separating synthetic (36/36) and live/Fake evidence, and save confirmation before 2026-12-31 20:45 IST.
