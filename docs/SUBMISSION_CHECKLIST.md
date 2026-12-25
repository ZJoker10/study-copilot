# Study Copilot — Final Submission Checklist

Status snapshot: **2026-12-26** (code HEAD `49da1d5` plus this audit-doc refresh; no push/deploy of the latest fixes, no tag move, and no Devpost submission has been performed for them). Earlier approved work through `a7adb01` is pushed to `origin/main` and `origin/competition/zyrelyx` and deployed on Render.
Official deadline: **2026-12-31 20:45 IST / 15:15 UTC / 10:15 EST** (see [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md)).
Full audit and risk register: [FINAL_SUBMISSION_AUDIT.md](FINAL_SUBMISSION_AUDIT.md).

This checklist separates what is **done and inspectable in the repository**, what requires an **entrant action** (identity/eligibility/Devpost), and what is **waiting for explicit approval** (push/deploy/video recording). Do not mark an item done without evidence.

## 1. Branch and commit reference

| Ref | Commit | Meaning |
|---|---|---|
| local `main` | `8a92a46` | Pre-competition release |
| `origin/main` / `origin/competition/zyrelyx` | `a7adb01` | Pushed and deployed on Render; includes Phase A–D, H1 demo-cache fix, and 50 MB upload limit |
| tag `v1.0-submission` | `8a92a46` | Existing tag on `main`; not moved |
| `backup-before-final` | `4895e79` | Backup ref; unchanged |
| `competition/zyrelyx` | `7ce9b1e` | Phase A: structured trace events, claim-level verification, exact planner budgets |
| `competition/zyrelyx` | `4a99ccd` | Competition requirements and audit docs |
| `competition/zyrelyx` | `57a7040` | Phase B: deterministic offline evaluation suite and report |
| `competition/zyrelyx` | `fd860e6` | Phase C: security headers/Origin check/run deadline/LRU cache/grade traceability + tests |
| `competition/zyrelyx` | `15e248a` | Phase D: architecture, pitch, final demo script, README refresh, checklist/limitations/attribution, and archive banners on stale docs |
| `competition/zyrelyx` | `01071c5` | H1 fix: stop sharing workspace-owned quiz IDs in demo cache; final adversarial review |
| `competition/zyrelyx` | `a7adb01` | Raise default PDF upload limit to 50 MB (env-configurable) |
| `competition/zyrelyx` | `508bed2` | **Local only:** use `LLM_MAX_OUTPUT_TOKENS=4096`; classify Groq `json_validate_failed` as `LLMInvalidOutput` |
| `competition/zyrelyx` | `49da1d5` | **Local only:** repair every deterministically rejected quiz draft once; require verbatim quotes |
| `competition/zyrelyx` | audit-doc commit on top of `49da1d5` (run `git log -1 --format=%H`) | **Local only:** this audit-doc refresh |

GitHub history and existing tags were not rewritten. Pushing `508bed2`/`49da1d5`/audit docs and deploying require new explicit approval.

## 2. Official deliverables

| ID | Requirement | Status | Evidence / next action |
|---|---|---|---|
| D1 | Working build and live deployment | **Partially met** | Live URL <https://study-copilot-xd5s.onrender.com/> serves `a7adb01` (`/health` returned HTTP 200 `{"status":"ok","version":"1.0.0"}` on 2026-12-26). Local commits `508bed2`/`49da1d5` are verified locally but not deployed; deploy only after approval, then check in a fresh incognito window. Live responses reported `primary_model: openai/gpt-oss-20b`; verify Render env model before submission. |
| D2 | Clean source code and architecture documentation | **Met in repo** | Public repo, MIT license, [ARCHITECTURE.md](ARCHITECTURE.md) with Mermaid diagrams, README links, module/API/data-model sections. |
| D3 | Technical walkthrough video (2–4 min, Public/Unlisted) | **Not met** | Script ready: [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md). Record after approved deployment, upload as Public/Unlisted, verify logged-out playback, add URL to Devpost. |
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

- [x] **Automated tests:** `92 passed` (`pytest -q`; one upstream `StarletteDeprecationWarning` from FastAPI TestClient, no failures).
- [x] **Lint:** `ruff check .` → `All checks passed!`
- [x] **JavaScript syntax:** `node --check app/static/app.js` → clean.
- [x] **Evaluation suite:** **36 / 36 checks across 8 scenarios**, pass rate 1.0; committed `latest_report.json`/`latest_report.md` match a fresh run byte-for-byte (verified by `tests/evaluation/test_evaluation_suite.py`). Labeled synthetic/deterministic, not live-model accuracy. See [EVALUATION.md](EVALUATION.md).
- [x] **Local browser E2E smoke (Playwright headless Chromium, local server with `FakeLLMProvider`, 1440×1000 and 390×844):** empty-first start (empty card visible, 0 doc cards, 0 example buttons), demo activation (4 docs, CS 210 title, 3 suggested questions), fact-checker **REJECTED** (`unsupported`) with trace auto-expanded (`aria-expanded=true`, 5 trace items), grounded Ask showing a cited answer with loading hidden, 2-question quiz + wrong-answer grade **GRADE VERIFIED** with plan v2 and trace `verify_grade` + `replan`, **Reset workspace** returning to empty (0 docs, 0 example buttons), mobile tabs visible and Study tools pane reachable. No console errors, page errors, failed requests, or HTTP ≥400 responses. This was local with the fake provider, not the live Groq deployment.
- [x] **Local curl smoke (uvicorn + fake provider):** `/health` returns 200 with CSP and hardening headers; cross-origin `POST /api/ask` with `Origin: https://evil.example` returns HTTP 403 `BAD_ORIGIN`; fresh cookie `/api/state` is `empty: true`; explicit demo activation yields 4 documents, 4 topics, plan version 1; cross-origin `POST /api/reset` returns 403 and leaves the demo intact.
- [x] **Hardening tests (`tests/test_hardening.py`, `tests/test_agents.py`, `tests/test_core.py`):** security headers/CSP on `/`, `/health`, assets, errors and relaxed `/docs` CSP; Origin allow/deny (evil, `null`, same-origin, `ALLOWED_ORIGINS`, proxy headers, no cookie minted on rejection); sync/async `RUN_DEADLINE_S=0.0` fail-closed 504 with persisted failed run and no cache; bounded LRU demo cache; grade verification details returned/traced/persisted; judge-rejected grade withheld without saving or plan mutation; legacy `answers` table migration adds `verification_json`.
- [x] **Local real-Groq checks on `49da1d5` (`openai/gpt-oss-20b`, Dec 26, 2026; local scripts, not Render):** quiz count=2 succeeded in 3.2 s with 2 verified questions; quiz count=4 succeeded in 61.9 s with 2 verified survivors out of 4 (2 deterministically rejected drafts each repaired once; 1 judge-rejected, 1 accepted) after multiple 429 waits; quiz→grade `"I don't know."`→plan succeeded in ~43 s with attempt-1 missing-citation rejection, repair, judge support, saved `0/7`, plan v2; probe+ask succeeded in 4.46 s with one 429. Free-tier headers showed 8,000 TPM / 100 requests/day. These are small-sample local observations, not a benchmark or proof of live Render behavior.
- [ ] **Post-deploy live check (pending approval):** fresh incognito E2E against a deployment containing `508bed2`/`49da1d5`; update README live notes with date/result; verify CSP does not break fonts/scripts and no console errors; confirm which Groq model Render actually uses.

## 4. Entrant and eligibility actions (not satisfiable from the repository)

From [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md) §2 and §7. The repository and docs make no eligibility claim; complete these before submitting:

- [ ] Confirm legal age of majority in country of residence (E1).
- [ ] Confirm **student-only** eligibility. The overview restricts entry to students; the rules page does not mention student status and a public forum question was unanswered. If status is ambiguous, email `zyrelyx@gmail.com` before submitting and keep the reply (E2).
- [ ] Confirm country/territory eligibility against Devpost registration terms (E3).
- [ ] Decide individual vs team (1–4 members), ensure all members are listed on Devpost and nobody is on another entry (E4).
- [ ] **Original build window / prior history:** all 45 commits reachable from code HEAD `49da1d5` are dated 2026-12-24 to 2026-12-26 (+01:00), inside the 2026-12-01 to 2026-12-31 submission window (audit-doc commits follow on 2026-12-26). However, the first commit is already a substantial scaffold, and earlier external hackathon/demo history cannot be proven or disproven by this repo. If any core code, prompts, or assets predate 2026-12-01 or were submitted elsewhere, disclose it to the organizer and ask for written confirmation. Never rewrite Git history (E5).
- [ ] Confirm original work and that all third-party components are credited in both README and Devpost; accept IP/showcase terms on Devpost (E7, E8).
- [ ] Keep written organizer replies; do not claim approval without a saved reply.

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
| Groq API | `openai/gpt-oss-120b` declared default in code/`render.yaml`; `openai/gpt-oss-20b` fallback; live responses on 2026-12-25–26 reported `openai/gpt-oss-20b` as primary, so verify the Render env and disclose the model actually used | Primary LLM provider (**documents as model credit in README; no vendor code bundled**) |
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
- [ ] **Repository URL:** https://github.com/ZJoker10/study-copilot (public; ensure the final competition commit is pushed only after approval)
- [ ] **Video URL:** Public/Unlisted 2–4 min walkthrough (pending recording/upload; verify logged-out playback)
- [ ] **Built With:** list every component from §5 (Python, FastAPI, Uvicorn, httpx, Pydantic, pypdf, python-multipart, reportlab, SQLite/FTS5, Groq, optional Google Gemini, Google Fonts, Render, GitHub Actions)
- [ ] **Architecture & Setup Summary:** concise description linking to README + `docs/ARCHITECTURE.md`; cover design, model/tool integrations, error/edge-case handling, how to run/test
- [ ] **How we tested:** 92-test pytest suite, 36/36 synthetic guardrail evaluation with byte-identical reports, local Playwright smoke, and clearly separated live/local-model observations with dates/models (including free-tier 429 waits and small-sample counts); do **not** present synthetic results as live-model accuracy
- [ ] **Limitations:** honest limits from README/ARCHITECTURE (ephemeral Render disk, anonymous workspaces, keyword retrieval only, no OCR/accounts, probe needs live judge, free-tier latency/quota)
- [ ] **Screenshots/media:** `docs/fact-checker-rejection.png` and `docs/plan-change.png` (captured on `main` @ `8a92a46`; refresh after deploy if desired)
- [ ] **Team/member list:** complete before deadline
- [ ] **Final review:** every link works logged out, no secrets/`.env` content in repo or video, README renders on GitHub, Mermaid diagrams render, no unsupported eligibility/compliance claims
- [ ] **Submit and save confirmation** (screenshot/email) before 2026-12-31 20:45 IST

## 7. Pending explicit approval (not done)

- [ ] Push exact local commits `508bed2`, `49da1d5`, and the audit-doc refresh (on `competition/zyrelyx`; optionally fast-forward `main` or open a PR) to GitHub without force-pushing or moving `v1.0-submission`.
- [ ] Deploy the approved commit to Render; run a fresh incognito live E2E (empty-first, demo, fact-checker rejection, ask, quiz/grade, plan change, study guide, own PDF upload, reset), record results/date/model in README.
- [ ] Record and upload the final 3-minute walkthrough using [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md), accounting for free-tier 429 waits.
- [ ] Resolve eligibility/build-window questions with `zyrelyx@gmail.com` and retain written replies; do not claim approval without a saved reply.
- [ ] Publish the Devpost submission and save confirmation before 2026-12-31 20:45 IST.

Until those approvals are given, `508bed2`/`49da1d5` and the audit-doc refresh stay local and the live app remains on `a7adb01`.
