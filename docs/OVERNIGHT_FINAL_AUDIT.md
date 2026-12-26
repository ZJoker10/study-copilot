# Study Copilot — Overnight Final Audit (2026-12-26)

**Repository:** `/home/zeyad/study-copilot` · <https://github.com/ZJoker10/study-copilot> (MIT)
**Live app:** <https://study-copilot-xd5s.onrender.com/>
**Event:** Zyrelyx Global AI Hackathon — <https://zyrelyx-global-ai-hackathon.devpost.com/rules>
**Deadline:** 2026-12-31 20:45 IST / 15:15 UTC / 10:15 EST
**Audited code state:** `competition/zyrelyx` at code commit `381c800fd2370552d4507a07accc615645ff89fa`, plus the documentation commits containing this report.
**Release state:** code commit `381c800` pushed fast-forward to `origin/competition/zyrelyx` and `origin/main`; documentation commits were pushed on top. Live Render deployment of code build `381c800` was **verified separately** at 2026-12-26 00:22:11 UTC via `/health` reporting `build: 381c800fd2370552d4507a07accc615645ff89fa` (read-only checks only; no live LLM E2E on `381c800`).

This report supersedes `docs/FINAL_SUBMISSION_AUDIT.md` where they differ. It separates local evidence, Fake-provider evidence, live observations, unresolved entrant actions, and unverified live-LLM behavior. No live model, deployment, upload, or organizer contact was fabricated.

**Refresh (2026-12-26, 00:36–00:38 UTC):** a fresh incognito live-LLM E2E passed on the deployed build reporting `373a050` (app/test code identical to `381c800`), observing live model `openai/gpt-oss-20b`; the final live walkthrough was recorded and approved locally at `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (not uploaded/published). The organizer eligibility email remains **unsent** because no configured mail/SMTP account exists in this environment; a ready-to-send draft is saved. Details: [LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md).

---

## A. Executive verdict and honest score

**Verdict: CONDITIONAL GO for submission — technical and video blockers cleared; entrant actions remain.**

- **Code and local evidence: GO for a hackathon prototype.** The required correctness, atomicity, idempotency, error-sanitization, trace, build-identifier, and UI-truthfulness fixes are implemented with regression tests. Local gates: **98 passed** (`pytest`), Ruff clean, JS syntax clean, **36/36 synthetic evaluation checks** byte-identical to committed reports, and a **real-lecture-PDF Playwright E2E** passed with a source-driven Fake provider.
- **Live deployment E2E: PASSED on deployed build `373a050` (app/test code identical to `381c800`) in a fresh incognito Playwright context, 2026-12-26 00:36–00:38 UTC.** Empty-first start (0 docs, 0 example buttons), demo course (4 PDFs, verified summary label), fact-checker **REJECTED** in 1.425 s (`5 steps · 1 rejected`), grounded ask **VERIFIED** in 1.910 s with `[1] Lecture 4, p. 4` and highlighted source page, 2-question quiz drafted and checked in 12.408 s (`6 steps · all checks passed`), deliberately wrong answer graded **0 / 6 · GRADE VERIFIED** in 18.687 s (`8 steps · 1 rejected and repaired`) with plan **v2**, study-guide PDF downloaded (6,708 bytes), and reset to empty-first. Zero console errors, page errors, failed requests, or HTTP ≥400. **Actual live model observed in the trace: `openai/gpt-oss-20b`.** The ~62 s free-tier token-window pacing wait before grading was real and shown in the recording. See [LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md).
- **Final walkthrough video: RECORDED AND APPROVED LOCALLY, NOT UPLOADED.** `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` — H.264, 1440×1000, 25 fps, AAC narration, **133.6 s (2:13.6)**, real-time unedited browser capture plus 5 s closing card; labeled with live URL, build, and observed model. Upload/publish requires explicit entrant action.
- **Submission package: NOT READY YET (entrant actions required).** The final live walkthrough has not been uploaded/published; no Devpost submission exists; the organizer email has not been sent because no configured mail/SMTP account exists here, and no eligibility/build-window reply exists.

**Honest scores (not inflated):**

| Dimension | Score | Rationale |
|---|---:|---|
| Technical code / hardening | **8.2 / 10** | Strong local tests, atomic grade+mastery+replan transaction, optional idempotent submission replay, full-gate quiz repair, sanitized errors, safe build ID, truthful UI/traces. Still a single-process prototype with keyword-only retrieval, ephemeral Render disk, free-tier rate limits, and verifier limits. |
| Submission readiness | **8.2 / 10** | Code is pushed, CI passed, live deployment and fresh incognito live-LLM E2E are verified (actual model `openai/gpt-oss-20b` disclosed), and the final 2:13.6 live walkthrough is recorded and locally approved. Still missing: walkthrough upload/publish, Devpost submission, and organizer reply on eligibility/build-window questions (email unsent — no mail account configured). |
| **Overall honest score** | **8.3 / 10** | Conditional GO; not a 9/10 submission until video upload, organizer eligibility reply, and Devpost completion are verified. |

---

## B. Git and release state

| Ref | State | Notes |
|---|---|---|
| `competition/zyrelyx` (local & `origin`) | code `381c800` + docs commits (latest docs refresh adds live-E2E evidence) | Code fix commit pushed fast-forward from `dad06d6`; docs commits pushed fast-forward on top; no history rewrite |
| `origin/main` | code `381c800` + docs commits (fast-forwarded via `HEAD:main`) | **local `main` was left untouched at `8a92a46`** (no reset/sync rewrite) |
| local `main` | `8a92a46` | Pre-competition branch, not modified |
| tag `v1.0-submission` | `8a92a46` | Not moved, deleted, or replaced |
| tag `backup-before-final` | `4895e79` | Unchanged |
| other branches | `feat/notebook-studio`, `final-submission`, `y2k-design` | Unchanged |

- **Preservation:** no force-push, no rebase, no history rewrite, no tag mutation, no reset of local `main`.
- **Push decision:** justified by final local release checks (98 tests, Ruff, JS syntax, byte-identical eval, real-PDF Fake-provider browser E2E, clean diff). Pushed only fast-forward to `competition/zyrelyx` and `main`.
- **CI:** GitHub Actions run `51869864943` for `381c800` on `main` completed with conclusion **success** (`https://github.com/ZJoker10/study-copilot/actions/runs/51869864943`). Prior run for `dad06d6` also succeeded. Documentation run `51870211313` for `a4659e4` also completed with conclusion **success** (`https://github.com/ZJoker10/study-copilot/actions/runs/51870211313`); the final status-correction docs commit has its own run after push.
- **Render deployment:** not triggered manually. Read-only `/health` at 00:19:30 UTC and 00:20:29 UTC returned HTTP 200 with no `build` field, but at **00:22:11 UTC** `/health` returned `{"status":"ok","version":"1.0.0","build":"381c800fd2370552d4507a07accc615645ff89fa"}`, and at **00:35:37 UTC** `/health` returned `{"status":"ok","version":"1.0.0","build":"373a050a2b43b6cc72a1ed685871117bfd411751"}` (`373a050` is a docs-only commit on top of code `381c800`). Root `/` returned HTTP 200, `/static/app.js` contains `Cited quotes checked verbatim` and `cached demo result`, and fresh-cookie `/api/state` returned `empty: true` with `max_upload_bytes: 52428800`. No manual deploy or Render env change was performed. A fresh incognito live-LLM E2E then passed on deployed build `373a050` (see Section D); docs-only commits after this will auto-deploy with their own build id and do not change application code.
- **Live model configuration:** **actual live model observed in the 00:36–00:38 UTC trace is `openai/gpt-oss-20b`** (`model_used` event and run result) while `render.yaml` still declares `openai/gpt-oss-120b`. Render dashboard/env was not inspected, so the cause of the difference is not asserted; the deployed behavior uses `openai/gpt-oss-20b` and that is the disclosed live model.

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
- **Not performed at 00:22 UTC:** live Groq calls (performed later, below), Render env/dashboard inspection, or model-config verification.

### Live incognito live-LLM E2E on deployed build `373a050` (code = `381c800`) — Dec 26, 2026, 00:36–00:38 UTC

Full report and raw log: [LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md), [evidence/live_walkthrough_2026-12-26.json](evidence/live_walkthrough_2026-12-26.json).

- Fresh Playwright Chromium incognito context against <https://study-copilot-xd5s.onrender.com/>; `/api/reset` called once before loading to clear the process-wide demo cache; no request interception, no staged responses, no Fake provider.
- `/health` at 00:35:37 UTC reported build `373a050a2b43b6cc72a1ed685871117bfd411751` (docs-only commit on top of code `381c800`).
- Empty-first: empty state visible, 0 document cards, 0 example buttons.
- Demo course: 4 PDFs, title `CS 210: Algorithms & Data Structures`, 3 suggested questions, summary badge `Cited quotes checked verbatim`.
- Fact-checker: **REJECTED** (`unsupported`), real quote from Lecture 4 p. 4 contradicted the false claim; trace `Checked · 5 steps · 1 rejected`; 1.425 s; source modal showed `Lecture 4, p. 4 of 4` with 1 verbatim highlight.
- Grounded ask `What edge weights does Dijkstra's algorithm require?`: **VERIFIED**, `[1] Lecture 4, p. 4` and `[2] Lecture 4, p. 3`; trace `Checked · 6 steps · all checks passed`; 1.910 s; citation modal highlighted 1 verbatim quote on page 4.
- 2-question quiz: drafted and fully checked in 12.408 s; `Question 1 of 2`; trace `Checked · 6 steps · all checks passed`.
- Deliberately wrong answer: **Score 0 / 6**, **GRADE VERIFIED**, honest scope note present, what-was-missing + where-to-read shown; trace `Checked · 8 steps · 1 rejected and repaired`; 18.687 s after a real ~62 s free-tier token-window countdown; plan **v2** shown in the grade card and Study plan panel with signed minute deltas (Asymptotic Analysis −11, BST/AVL +33, Graphs/Shortest Paths −11, Sorting/Quicksort −11).
- Study-guide PDF downloaded: 6,708 bytes (`evidence/live_walkthrough_study_guide_2026-12-26.pdf`).
- Reset: 0 document cards, 0 example buttons, empty state visible again.
- **Actual live model observed:** `openai/gpt-oss-20b` (first `model_used` event at 00:36:32.642 UTC; visible in the video trace panel).
- **Problems:** 0 console errors, 0 page errors, 0 failed requests, 0 HTTP ≥400 responses; all API calls returned 200.
- Screenshots captured locally at `/tmp/opencode/live_walkthrough_shots/` (not committed).

---

## E. Remaining issues and prototype limitations

**Release / verification gaps**

- **Live E2E cleared:** fresh incognito live-LLM E2E passed on deployed build `373a050` (code = `381c800`) at 00:36–00:38 UTC with zero browser/network problems; actual live model `openai/gpt-oss-20b` observed in the trace. Evidence in Section D / [LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md).
- **Model manifest vs deployed behavior:** deployed live trace uses `openai/gpt-oss-20b` while `render.yaml` declares `openai/gpt-oss-120b`; Render env was not inspected. Do not change Render env without explicit approval; README and Devpost should disclose the observed live model `openai/gpt-oss-20b`.
- The live E2E exercised one 2-question quiz and one grade on the demo course; it did not re-test uploaded-PDF flows on the deployed build (covered by local real-lecture Fake-provider E2E) or a second live question. No extra live Groq calls were made after the E2E; historical local real-Groq observations on `49da1d5` remain historical.
- Free-tier limits (observed 8,000 TPM / 100 RPD) caused a real ~62 s token-window wait before grading in the live E2E; multi-call workflows can still wait through 429s, return fewer questions than requested, and end in `QUOTA_EXCEEDED` if retries exhaust.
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

- Legal age of majority, student-only eligibility (rules page vs overview ambiguity), country/territory, individual-vs-team/one-entry, and original-build-window/prior-hackathon history are not provable from the repo and remain unresolved. **The organizer email was NOT sent:** no configured mail CLI/client or SMTP account exists in this environment (no `himalaya`/`mail`/`mutt`/`sendmail`/`msmtp`; Odysseus `email_accounts` table empty and no SMTP settings; Evolution has no mail account; no SMTP env vars; no logged-in browser profile). No organizer approval is claimed and no reply exists.
- No walkthrough video has been uploaded/published; no Devpost submission or confirmation exists.

**Organizer eligibility clarification draft (READY — NOT SENT; saved as `docs/ORGANIZER_EMAIL_DRAFT.eml` for sending to `zyrelyx@gmail.com` from a configured mail account):**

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
> Zeyad Kandil (GitHub: ZJoker10)
> Repository: https://github.com/ZJoker10/study-copilot

- **Status:** ready-to-send only; **not sent** because no usable mail channel is configured here. The entrant must send it from their own mail account, keep the sent message, and keep the full written reply; do not submit eligibility claims without a reply (or explicitly accept the unresolved risk without fabricating approval).

---

## F. Screen recording status

### Final live walkthrough (recorded and approved locally — NOT uploaded/published)

- **Artifact:** `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (outside repo; **not uploaded, published, committed, or linked in Devpost**).
- **How produced:** genuine Playwright `recordVideo` capture of the live incognito session above against the deployed Render build `373a050` (real live Groq model `openai/gpt-oss-20b`), followed by a 5 s evidence closing card. The 128.6 s browser session is unedited and real-time, including the ~62 s free-tier token-window countdown before grading (no cuts, no speed-ups).
- **Contents shown:** empty-first start → demo course (4 PDFs, `Cited quotes checked verbatim`) → fact-checker **REJECTED** + source highlight → grounded ask **VERIFIED** + source highlight → 2-question quiz (`Question 1 of 2`, `Checked · 6 steps · all checks passed`) → deliberately wrong answer → **GRADE VERIFIED · 0 / 6** with 1 rejected-and-repaired grader trace → plan **v2** + signed minute deltas → study-guide PDF download → reset to empty-first.
- **Honesty labels:** persistent top banner `LIVE DEMO · study-copilot-xd5s.onrender.com · fresh incognito · build 373a050 · model: openai/gpt-oss-20b`; per-step bottom captions; closing card with evidence summary; synthesized voiceover (`edge-tts` `en-US-AriaNeural`) only narrates what is on screen. No response or UI state was staged.
- **Verified playback file:** H.264 (`yuv420p`), 1440×1000, 25 fps, AAC 48 kHz mono, **133.6 s (2:13.6)**, ~7.7 MB, `+faststart`. Extracted frames inspected at empty-first, probe rejection, verified answer, source highlight, grade/plan v2, and closing card; audio levels mean −23 dB / max −2 dB with no clipping. **Status: approved locally as the final walkthrough.**
- **Remaining:** upload as Public/Unlisted only after explicit entrant approval, verify logged-out playback, and add the URL to Devpost.

### Earlier local Fake-provider preview (retained, not the final walkthrough)

- `/home/zeyad/Desktop/study-copilot-local-demo.mp4` — H.264, 1440×1000, 25 fps, 22.08 s, ~1.3 MB, visibly labeled `LOCAL DEMO · Fake provider ... · real lecture PDF L07`; genuine local technical preview only.

---

## G. Submission readiness checklist

| Item | Status | Evidence / next action |
|---|---|---|
| Working app + clean repo | **Met locally** | `381c800` + docs; 98 tests, Ruff, JS check, eval reproducible |
| Pushed source | **Met** | `origin/competition/zyrelyx` and `origin/main` fast-forwarded to `381c800` + docs commits |
| Deployment of pushed commit | **Met (live E2E verified)** | `/health` build `381c800fd...` at 00:22 UTC and `373a050a...` at 00:35 UTC; fresh incognito live E2E passed on deployed build `373a050` (app/test code = `381c800`) at 00:36–00:38 UTC with 0 errors |
| Live model config disclosed | **Met (observed live)** | Actual live trace model `openai/gpt-oss-20b` observed in `model_used` and run trace; `render.yaml` manifest still declares 120b, Render env not inspected; disclose observed live model |
| Architecture/setup docs | **Met** | README, `docs/ARCHITECTURE.md`, this audit, checklist, pitch, live E2E report |
| Public/Unlisted 2–4 min walkthrough | **Recorded & approved locally; upload not met** | `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (2:13.6, H.264 1440×1000, live deployed build, narrated) is ready; upload as Public/Unlisted only after explicit approval, verify logged-out playback |
| Devpost submission before deadline | **Not met** | Fill fields using `docs/SUBMISSION_CHECKLIST.md` / `docs/COMPETITION_PITCH.md`; use live E2E evidence honestly, save confirmation |
| Eligibility & prior-history clarification | **Open — email unsent** | Ready-to-send draft at `docs/ORGANIZER_EMAIL_DRAFT.eml` (entrant details filled); no configured mail account here, so entrant must send to `zyrelyx@gmail.com` and keep written reply |
| Key rotation/hygiene & no secrets | **Met in tracked files** | `.env` untouched/ignored; `/health` exposes safe build ID only |

**Release conclusion:** code is pushed, CI passed, deployed build `373a050` (code = `381c800`) passed a fresh incognito live-LLM E2E with actual model `openai/gpt-oss-20b` disclosed, and the final 2:13.6 live walkthrough is recorded and locally approved. Submission remains **CONDITIONAL GO** pending only entrant actions: publish the approved walkthrough, send the eligibility/build-window email and keep any written reply, and complete Devpost honestly before the deadline.

---

## H. Limitations, disclosure, and next actions

**What is proven:** local correctness/regression behavior under deterministic Fake LLM outputs against real SQLite/planner/verifier/UI code; real lecture PDF ingestion/retrieval/quote-highlighting in a real browser; byte-reproducible synthetic guardrail evaluation; atomic rollback/idempotency/failure-injection tests; safe error/build-ID behavior; Render serving code build `381c800`/docs `373a050`; **fresh incognito live Groq E2E on the deployed build** (probe rejected, grounded answer verified with source highlight, 2-question quiz checked, wrong answer graded `0/6 · GRADE VERIFIED` after 1 rejected-and-repaired draft, plan v2, study-guide PDF, reset; zero browser/network problems; observed live model `openai/gpt-oss-20b`); **final 2:13.6 live walkthrough** recorded from that session, inspected, and approved locally.

**What is not proven:** live-model accuracy or judge quality beyond this one E2E (small-sample, demo course); uploaded-PDF behavior on the deployed build (local Fake-provider real-PDF E2E only); Render production stability under concurrent load, cold-start UX on the new build, and free-tier quota behavior beyond the observed ~62 s token-window wait; cause of the manifest 120b vs observed live 20b difference (Render env not inspected); human-equivalent grading; semantic entailment of course summaries; eligibility/original-build-window acceptance by the organizer.

**Next actions (entrant actions only — technical blockers cleared):**

1. Send the ready-to-send organizer clarification (`docs/ORGANIZER_EMAIL_DRAFT.eml`) to `zyrelyx@gmail.com` from a configured mail account; save the sent message and any written reply. Do not claim approval without a reply.
2. Upload `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` as Public/Unlisted only after explicit approval, verify logged-out playback, and use that URL in Devpost.
3. Complete and submit Devpost honestly (disclose observed live model `openai/gpt-oss-20b`, 98 tests, 36/36 synthetic guardrail evaluation labeled synthetic, live E2E and Fake-provider evidence kept separate), and save confirmation before 2026-12-31 20:45 IST.
4. After the final docs commit is pushed, check its CI run and `/health` build id separately (docs-only commits do not change application code).
