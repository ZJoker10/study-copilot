# Study Copilot — Final Submission Checklist

Status snapshot: **2026-12-26** (code HEAD `381c800` pushed fast-forward to `origin/competition/zyrelyx` and `origin/main`, with documentation commits on top; GitHub Actions for `381c800` passed). No tag was moved, and no Devpost submission exists. Live Render deployment of `381c800` was **verified** at 00:22:11 UTC (`build: 381c800fd...`); at 00:35:37 UTC `/health` reported `build: 373a050a...` (docs-only commit on top of code `381c800`). **A fresh incognito live-LLM E2E then passed on that deployed build at 00:36–00:38 UTC** (probe rejected, grounded ask verified with source highlight, 2-question quiz checked, wrong answer graded `0/6 · GRADE VERIFIED` with 1 rejected-and-repaired draft, plan v2, study-guide PDF, reset; 0 console/network/HTTP errors; observed live model **`openai/gpt-oss-20b`**). The final live walkthrough is **recorded and approved locally** at `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (2:13.6) but **not uploaded/published**. The organizer eligibility email is **unsent** (no configured mail/SMTP account here); a ready-to-send draft is at `docs/ORGANIZER_EMAIL_DRAFT.eml`.
Official deadline: **2026-12-31 20:45 IST / 15:15 UTC / 10:15 EST** (see [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md)).
Authoritative full audit: [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md) (supersedes the earlier [FINAL_SUBMISSION_AUDIT.md](FINAL_SUBMISSION_AUDIT.md)).

This checklist separates what is **done and inspectable in the repository**, what requires an **entrant action** (identity/eligibility/Devpost), and what still requires **verification or explicit approval** (deployment check, video publication, organizer contact). Do not mark an item done without evidence.

## 1. Branch and commit reference

| Ref | Commit | Meaning |
|---|---|---|
| local `main` | `8a92a46` | Pre-competition release; left untouched (not reset/synced) |
| `origin/main` / `origin/competition/zyrelyx` | `381c800` + docs commits | Pushed fast-forward; includes Phase A–D, H1, 50 MB upload limit, H2/H3 quiz fixes, atomic/idempotent grade persistence, sanitized errors, safe `/health` build id, and truthful UI/traces |
| live Render `/health` | build `381c800fd2370552d4507a07accc615645ff89fa` at 00:22:11 UTC; build `373a050a2b43b6cc72a1ed685871117bfd411751` (docs-only, code = `381c800`) at 00:35:37 UTC | Deployment verified via `/health` and read-only checks; fresh incognito live-LLM E2E passed on `373a050` at 00:36–00:38 UTC with observed model `openai/gpt-oss-20b` and zero browser/network errors. Later docs-only commits auto-deploy with their own build id; verify `/health` after final push |
| tag `v1.0-submission` | `8a92a46` | Existing tag on `main`; not moved |
| `backup-before-final` | `4895e79` | Backup ref; unchanged |
| `competition/zyrelyx` | `7ce9b1e` | Phase A: structured trace events, claim-level verification, exact planner budgets |
| `competition/zyrelyx` | `4a99ccd` | Competition requirements and audit docs |
| `competition/zyrelyx` | `57a7040` | Phase B: deterministic offline evaluation suite and report |
| `competition/zyrelyx` | `fd860e6` | Phase C: security headers/Origin check/run deadline/LRU cache/grade traceability + tests |
| `competition/zyrelyx` | `15e248a` | Phase D: architecture, pitch, final demo script, README refresh, checklist/limitations/attribution, and archive banners on stale docs |
| `competition/zyrelyx` | `01071c5` | H1 fix: stop sharing workspace-owned quiz IDs in demo cache; final adversarial review |
| `competition/zyrelyx` | `a7adb01` | Raise default PDF upload limit to 50 MB (env-configurable) |
| `competition/zyrelyx` | `508bed2` | Pushed: use `LLM_MAX_OUTPUT_TOKENS=4096`; classify Groq `json_validate_failed` as `LLMInvalidOutput` |
| `competition/zyrelyx` | `49da1d5` | Pushed: repair every deterministically rejected quiz draft once; require verbatim quotes |
| `competition/zyrelyx` | `381c800` | Pushed: atomic/idempotent grade persistence, full-gate repaired-quiz verification, sanitized errors, safe `/health` build id, truthful UI/traces, reload quiz restore, 98-test suite |
| `competition/zyrelyx` | final docs commit on top of `381c800` | Current docs refresh + [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md) |

GitHub history and existing tags were not rewritten; no force-push, rebase, tag move, or local `main` reset was performed. No Render env vars were changed and no manual deploy or video upload was triggered.

## 2. Official deliverables

| ID | Requirement | Status | Evidence / next action |
|---|---|---|---|
| D1 | Working build and live deployment | **Met (deployment + fresh live E2E verified)** | Source `381c800` is pushed to `origin/main` and `origin/competition/zyrelyx` with CI success. Live URL <https://study-copilot-xd5s.onrender.com/> reported `build: 373a050a...` at 00:35 UTC (docs-only on code `381c800`); fresh incognito live-LLM E2E at 00:36–00:38 UTC passed with observed live model **`openai/gpt-oss-20b`**, zero console/page/network/HTTP errors ([LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md)). `render.yaml` still declares `120b`; Render env was not inspected — disclose observed `openai/gpt-oss-20b`. |
| D2 | Clean source code and architecture documentation | **Met in repo** | Public repo, MIT license, [ARCHITECTURE.md](ARCHITECTURE.md) with Mermaid diagrams, README links, module/API/data-model sections. |
| D3 | Technical walkthrough video (2–4 min, Public/Unlisted) | **Recorded & approved locally; upload not met** | Final live walkthrough at `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (H.264 1440×1000, 25 fps, 2:13.6, AAC narration, labeled with live URL/build/model `openai/gpt-oss-20b`; unedited real-time live capture + 5 s closing card). Upload Public/Unlisted only after explicit approval, verify logged-out playback, add URL to Devpost. Not uploaded/published. |
| D4 | Architecture and setup summary | **Met in repo** | [ARCHITECTURE.md](ARCHITECTURE.md), [COMPETITION_PITCH.md](COMPETITION_PITCH.md), README setup/tests/limitations/attribution; copy final summary into Devpost. |
| D5 | Complete Devpost submission before deadline | **Not met** | Submit all fields/links/media before 2026-12-31 20:45 IST; save confirmation. See §6. |

Requirement-by-requirement status and sources: [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md). Baseline findings and completed phases: [COMPETITION_AUDIT.md](COMPETITION_AUDIT.md).

## 3. Local verification gate (run on current branch)

Commands from the repository root. Use `env -u PYTHONPATH` locally so inherited ROS 2 paths do not load pytest plugins.

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q
env -u PYTHONPATH .venv/bin/ruff check .
node --check app/static/app.js
env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation \
  --json-out tests/evaluation/latest_report.json \
  --markdown-out tests/evaluation/latest_report.md
env -u PYTHONPATH .venv/bin/python -m pytest tests/evaluation -q
```

Observed results on the current branch (rerun after any code change):

- [x] **Automated tests (`381c800`):** `98 passed` (`env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts="" -p no:cacheprovider -q`; one upstream `StarletteDeprecationWarning` from FastAPI TestClient, no failures). GitHub Actions for `381c800` on `main` completed with `success` (run 51869864943).
- [x] **Lint:** `env -u PYTHONPATH .venv/bin/ruff check --no-cache .` → `All checks passed!`
- [x] **JavaScript syntax:** `node --check app/static/app.js` → clean.
- [x] **Evaluation suite:** **36 / 36 checks across 8 scenarios**, pass rate 1.0; committed `latest_report.json`/`latest_report.md` match a fresh run byte-for-byte (`JSON_MATCH`, `MD_MATCH`). Labeled synthetic/deterministic, not live-model accuracy. See [EVALUATION.md](EVALUATION.md).
- [x] **Local browser E2E smoke (Playwright headless Chromium, local server with `FakeLLMProvider`, 1440×1000 and 390×844):** empty-first start (empty card visible, 0 doc cards, 0 example buttons), demo activation (4 docs, CS 210 title, 3 suggested questions), fact-checker **REJECTED** (`unsupported`) with trace auto-expanded (`aria-expanded=true`, 5 trace items), grounded Ask showing a cited answer with loading hidden, 2-question quiz + wrong-answer grade **GRADE VERIFIED** with plan v2 and trace `verify_grade` + `replan`, **Reset workspace** returning to empty (0 docs, 0 example buttons), mobile tabs visible and Study tools pane reachable. No console errors, page errors, failed requests, or HTTP ≥400 responses. This was local with the fake provider, not the live Groq deployment.
- [x] **Real-lecture-PDF browser E2E on `381c800` (Playwright + source-driven `FakeLLMProvider`, local, Dec 26, 2026):** uploaded real `L07_linear_classifiers.pdf` (2 pages, verified summary labelled `Cited quotes checked verbatim`), asked a question with citation `[1] L07_linear_classifiers.pdf, p. 1` and 1 highlighted verbatim mark, repeated the question as a fresh non-cached run, generated and graded a 2-question quiz (`GRADE VERIFIED`, plan v2, final `6 / 6`), reloaded and restored the persisted quiz, uploaded real `L12_ann.pdf` into the same course, checked mobile tabs/Study tools, and verified a demo workspace's second identical ask is labelled `Checked · cached demo result (no fresh model or verifier call)` with `Cached demo answer reused`. No console/page/network errors. Local Fake-provider evidence, not live Groq or Render.
- [x] **Local curl smoke (uvicorn + fake provider):** `/health` returns 200 with CSP and hardening headers; cross-origin `POST /api/ask` with `Origin: https://evil.example` returns HTTP 403 `BAD_ORIGIN`; fresh cookie `/api/state` is `empty: true`; explicit demo activation yields 4 documents, 4 topics, plan version 1; cross-origin `POST /api/reset` returns 403 and leaves the demo intact.
- [x] **Hardening tests (`tests/test_hardening.py`, `tests/test_agents.py`, `tests/test_core.py`, `tests/test_ui.py`):** security headers/CSP on `/`, `/health`, assets, errors and relaxed `/docs` CSP; Origin allow/deny (evil, `null`, same-origin, `ALLOWED_ORIGINS`, proxy headers, no cookie minted on rejection); sync/async `RUN_DEADLINE_S=0.0` fail-closed 504 with persisted failed run and no cache; bounded LRU demo cache; grade verification details returned/traced/persisted; judge-rejected grade withheld without saving or plan mutation; legacy `answers` table migration adds `verification_json`; repaired quiz drafts pass full batch-judge verification; grade rollback/idempotent replay/different-key/retry-safe finalization; sanitized INTERNAL errors; safe `/health` build id; latest-quiz restore and truthful UI copy; note that the pre-`381c800` 92-test local real-Groq checks below are historical evidence, not rerun on `381c800`.
- [x] **Historical local real-Groq checks on `49da1d5` (`openai/gpt-oss-20b`, Dec 26, 2026; local scripts, not Render):** quiz count=2 succeeded in 3.2 s with 2 verified questions; quiz count=4 succeeded in 61.9 s with 2 verified survivors out of 4 (2 deterministically rejected drafts each repaired once; 1 judge-rejected, 1 accepted) after multiple 429 waits; quiz→grade `"I don't know."`→plan succeeded in ~43 s with attempt-1 missing-citation rejection, repair, judge support, saved `0/7`, plan v2; probe+ask succeeded in 4.46 s with one 429. Free-tier headers showed 8,000 TPM / 100 requests/day. These are small-sample local observations, not a benchmark or proof of live Render behavior.
- [x] **Post-deploy deployment check (read-only, 2026-12-26 00:22 UTC):** `/health` and `/healthz` report `build: 381c800fd2370552d4507a07accc615645ff89fa`; root `/` returns HTTP 200; `/static/app.js` contains `Cited quotes checked verbatim` and `cached demo result`; fresh-cookie `/api/state` is empty-first with 50 MB limit.
- [x] **Live LLM/browser E2E on deployed build `373a050` (app/test code = `381c800`), Dec 26, 2026 00:36–00:38 UTC:** fresh incognito Playwright context, `/api/reset` cleared demo cache before loading, no interception/staging. Empty-first (0 docs, 0 example buttons) → demo 4 PDFs + `Cited quotes checked verbatim` → fact-checker **REJECTED** 1.425 s (`Checked · 5 steps · 1 rejected`) + source highlight → grounded ask **VERIFIED** 1.910 s (`Checked · 6 steps · all checks passed`) + highlighted citation `Lecture 4, p. 4` → 2-question quiz checked 12.408 s (`Question 1 of 2`) → wrong answer **0 / 6 · GRADE VERIFIED** 18.687 s (`Checked · 8 steps · 1 rejected and repaired`) after real ~62 s free-tier token-window countdown → plan **v2** → study-guide PDF 6,708 bytes → reset to empty-first. **Observed live model `openai/gpt-oss-20b`.** 0 console/page/network/HTTP ≥400 errors. Raw log `docs/evidence/live_walkthrough_2026-12-26.json`; report [LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md). Final live walkthrough recorded locally at `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (2:13.6, not uploaded/published).

## 4. Entrant and eligibility actions (not satisfiable from the repository)

From [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md) §2 and §7. The repository and docs make no eligibility claim; complete these before submitting:

- [ ] Confirm legal age of majority in country of residence (E1).
- [ ] Confirm **student-only** eligibility. The overview restricts entry to students; the rules page does not mention student status and a public forum question was unanswered. If status is ambiguous, email `zyrelyx@gmail.com` before submitting and keep the reply (E2). **Email NOT SENT:** no mail CLI/SMTP/browser account is configured in this environment; ready-to-send draft with entrant details is saved at `docs/ORGANIZER_EMAIL_DRAFT.eml`.
- [ ] Confirm country/territory eligibility against Devpost registration terms (E3).
- [ ] Decide individual vs team (1–4 members), ensure all members are listed on Devpost and nobody is on another entry (E4).
- [ ] **Original build window / prior history:** all code commits reachable through `381c800` (47 commits before the final docs commit) are dated 2026-12-24 to 2026-12-26 (+01:00), inside the 2026-12-01 to 2026-12-31 submission window (final docs commit follows on 2026-12-26). However, the first commit is already a substantial scaffold, and earlier external hackathon/demo history cannot be proven or disproven by this repo. If any core code, prompts, or assets predate 2026-12-01 or were submitted elsewhere, disclose it to the organizer and ask for written confirmation. Never rewrite Git history (E5).
- [ ] Confirm original work and that all third-party components are credited in both README and Devpost; accept IP/showcase terms on Devpost (E7, E8).
- [ ] Send `docs/ORGANIZER_EMAIL_DRAFT.eml` from a configured mail account, keep the sent evidence, and keep written organizer replies; do not claim approval without a saved reply.

## 5. Attribution and disclosure (for README + Devpost "Built With")

Every direct runtime/dev library, external service, model, and hosted font must be credited. Current authoritative list (also in README):

| Component | Version / detail | Role |
|---|---|---|
| Python | 3.12 | Runtime |
| FastAPI | 0.168.4 | HTTP API and static assets |
| Uvicorn | 0.58.0 | ASGI server |
| httpx | 0.29.0 | Direct REST calls to LLM providers |
| Pydantic | 2.14.4 | Validated structured outputs |
| pypdf | 7.4.2 | PDF text extraction |
| python-multipart | 0.0.37 | Multipart uploads |
| reportlab | unpinned in requirements/pyproject | Demo lecture PDF build script; study-guide PDF export |
| SQLite + FTS5 | Python stdlib `sqlite3` | Persistence and keyword retrieval |
| pytest, ruff | dev/test | Tests and linting |
| Groq API | `openai/gpt-oss-120b` declared default in code/`render.yaml`; `openai/gpt-oss-20b` fallback; **live traces on 2026-12-25–26 including the 00:36–00:38 UTC E2E actually used `openai/gpt-oss-20b`** — disclose `openai/gpt-oss-20b` as the deployed live model (Render env not inspected) | Primary LLM provider (**documents as model credit in README; no vendor code bundled**) |
| Google Gemini API | optional provider, default `gemini-3.5-flash-lite`; embedding settings exist but retrieval does not use embeddings | Optional env-switchable LLM provider |
| Google Fonts | Nunito Sans, Space Mono, Press Start 2P | Frontend typography via `fonts.googleapis.com` / `fonts.gstatic.com` |
| Render | free web service (`render.yaml`) | Hosting |
| GitHub + GitHub Actions | CI workflow | Source hosting and CI |
| Original project assets | Four CS 210 lectures (Markdown + reportlab-generated PDFs in `seed/`), inline SVG icons, prompts, UI | Original work released under MIT |

No agent framework, vector database, embedding model in the retrieval path, OCR library, or frontend framework is used.

## 6. Devpost submission fields

Use [COMPETITION_PITCH.md](COMPETITION_PITCH.md) and [ARCHITECTURE.md](ARCHITECTURE.md) as source material; keep claims traceable to this repo.

- [ ] **Project name:** Study Copilot
- [ ] **Tagline:** Exam prep that fact-checks itself
- [ ] **Live URL:** https://study-copilot-xd5s.onrender.com/ (test in incognito after deploy; note free-tier cold start in description)
- [ ] **Repository URL:** https://github.com/ZJoker10/study-copilot (public; `381c800` + final docs commit pushed to `origin/main` and `origin/competition/zyrelyx`)
- [ ] **Video URL:** Public/Unlisted 2–4 min walkthrough — final live file recorded/approved locally at `/home/zeyad/Desktop/study-copilot-live-walkthrough.mp4` (2:13.6, live build `373a050`, observed model `openai/gpt-oss-20b`); upload/publish not yet performed. Earlier `/home/zeyad/Desktop/study-copilot-local-demo.mp4` is only a labeled local Fake-provider preview and is not the final walkthrough
- [ ] **Built With:** list every component from §5 (Python, FastAPI, Uvicorn, httpx, Pydantic, pypdf, python-multipart, reportlab, SQLite/FTS5, Groq, optional Google Gemini, Google Fonts, Render, GitHub Actions)
- [ ] **Architecture & Setup Summary:** concise description linking to README + `docs/ARCHITECTURE.md`; cover design, model/tool integrations, error/edge-case handling, how to run/test
- [ ] **How we tested:** 98-test pytest suite on `381c800`, 36/36 synthetic guardrail evaluation with byte-identical reports, local Playwright smoke plus real-lecture-PDF Fake-provider E2E, and clearly separated live/local-model observations with dates/models (including free-tier 429 waits and small-sample counts); do **not** present synthetic or Fake-provider results as live-model accuracy
- [ ] **Limitations:** honest limits from README/ARCHITECTURE (ephemeral Render disk, anonymous workspaces, keyword retrieval only, no OCR/accounts, probe needs live judge, free-tier latency/quota)
- [ ] **Screenshots/media:** `docs/fact-checker-rejection.png` and `docs/plan-change.png` (captured on `main` @ `8a92a46`; refresh after deploy if desired)
- [ ] **Team/member list:** complete before deadline
- [ ] **Final review:** every link works logged out, no secrets/`.env` content in repo or video, README renders on GitHub, Mermaid diagrams render, no unsupported eligibility/compliance claims
- [ ] **Submit and save confirmation** (screenshot/email) before 2026-12-31 20:45 IST

## 7. Pending verification / explicit approval (not done)

- [x] Push code commits through `381c800` fast-forward to `origin/competition/zyrelyx` and `origin/main`, plus the final documentation commit, without force-pushing or moving `v1.0-submission`.
- [x] Verify Render deployment of `381c800` via `/health` and read-only checks (`build` matched at 2026-12-26 00:22:11 UTC; no manual deploy or Render env change). Remaining: run a fresh incognito live-LLM E2E on `381c800` (empty-first, demo, fact-checker rejection, ask, quiz/grade, plan change, study guide, own PDF upload, reset as quota allows), record results/date/model in README.
- [ ] Record and upload the final 3-minute walkthrough using [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md), accounting for free-tier 429 waits; upload/publish requires explicit approval. A genuine local labeled Fake-provider preview (`/home/zeyad/Desktop/study-copilot-local-demo.mp4`, 22.08 s) exists but is not the final live walkthrough.
- [ ] Resolve eligibility/build-window questions with `zyrelyx@gmail.com` and retain written replies; no organizer message has been sent and no approval is claimed.
- [ ] Publish the Devpost submission and save confirmation before 2026-12-31 20:45 IST.

Deployment of `381c800` is verified via `/health` and read-only checks. Until live-LLM verification on `381c800`, video upload, and eligibility are resolved, the submission remains **CONDITIONAL GO** as stated in [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md).
