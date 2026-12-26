# Zyrelyx Global AI Hackathon — Requirements and Compliance Record

Research date: **2026-12-25** (UTC); refreshed **2026-12-26**. Repository baseline: `8a92a467965c2f9a3ce2640fd1a9b5295af47294` (`main`, tag `v1.0-submission`). Working branch: `competition/zyrelyx` at code commit `381c800` plus documentation commits. Code through `381c800` is pushed fast-forward to `origin/main` and `origin/competition/zyrelyx`; GitHub Actions for `381c800` passed. Live Render deployment of `381c800` was **verified** at 2026-12-26 00:22:11 UTC (`/health` and `/healthz` returned `build: 381c800fd2370552d4507a07accc615645ff89fa`; read-only static/empty-state checks matched). No live-Groq E2E was rerun on `381c800`.

**Status update (2026-12-26):** Phases A–D and H1 were deployed earlier as `a7adb01`. Commits through `381c800` add the H2 output-token/error-classification fix (`508bed2`), per-draft quiz repair (`49da1d5`), and atomic/idempotent grade persistence, full-gate repaired-quiz verification, sanitized errors, safe `/health` build id, and truthful UI/traces (`381c800`). Local verification on `381c800`: **98 passing tests**, Ruff clean, JS syntax clean, **36/36 deterministic synthetic evaluation checks** byte-identical to committed reports, and a real-lecture-PDF Playwright E2E with a source-driven Fake provider (not live Groq). Render deployment of `381c800` is verified via `/health` build id at 00:22:11 UTC plus read-only root/static/empty-state checks; no live-Groq E2E was rerun on `381c800`. Historical local real-Groq checks on `49da1d5` (`openai/gpt-oss-20b`) remain small-sample observations. Live responses previously reported `primary_model: openai/gpt-oss-20b`; Render env was not inspected. Still not done: fresh incognito live-LLM E2E/model check on `381c800`, record/upload video with approval, complete Devpost, and resolve all entrant eligibility/identity disclosures in §2 and §7. See [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md) (authoritative), [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md), and historical [FINAL_SUBMISSION_AUDIT.md](FINAL_SUBMISSION_AUDIT.md).

This document records what the official sources say, what Study Copilot can prove today, and what is still missing. A requirement is marked **Met** only when there is an artifact that can be inspected. **Unverified** means the repository cannot answer the question (for example, the entrant's student status or whether a video was uploaded). **Not met** means a required artifact does not exist yet.

## 1. Official sources inspected

| ID | Source | URL |
|---|---|---|
| S1 | Devpost overview, requirements, prizes, judging criteria | https://zyrelyx-global-ai-hackathon.devpost.com/ |
| S2 | Devpost rules | https://zyrelyx-global-ai-hackathon.devpost.com/rules |
| S3 | Devpost schedule | https://zyrelyx-global-ai-hackathon.devpost.com/details/dates |
| S4 | Devpost resources | https://zyrelyx-global-ai-hackathon.devpost.com/resources |
| S5 | Devpost updates | https://zyrelyx-global-ai-hackathon.devpost.com/updates |
| S6 | Public discussions (eligibility questions, no organizer answers as of research date) | https://zyrelyx-global-ai-hackathon.devpost.com/forum_topics |
| S7 | Organizer contact listed on Devpost | mailto:zyrelyx@gmail.com |

The rules page has no separate downloadable rules PDF. The overview, rules, schedule, and resources pages are the authoritative public statements available at research time. The Zyrelyx product site (`https://www.zyrelyx.com/`) is a creator-commerce site and did not link to the hackathon.

## 2. Eligibility and entrant obligations

| ID | Official requirement (source) | Exact meaning | Study Copilot status | Evidence | Missing evidence / action |
|---|---|---|---|---|---|
| E1 | "Above legal age of majority in country of residence" (S1) | Entrant must be of legal age where they live. | **Unverified** | Repo has no entrant identity or age data. | Entrant must confirm and be prepared to verify if asked. |
| E2 | "Students only"; "Companies/professional organizations excluded from participation" (S1) | Entrants must be students, not companies or professional organizations. A public forum question about independent non-student builders was unanswered at research time (S6). | **Unverified** | Repo has no enrollment or affiliation evidence. | Entrant must confirm student status. If status is ambiguous, email `zyrelyx@gmail.com` before submitting and keep the reply. Do not claim eligibility in the submission. |
| E3 | "All countries/territories, excluding standard exceptions" (S1) | Some jurisdictions are excluded by standard hackathon rules. | **Unverified** | Entrant location is not recorded in the repo. | Entrant must confirm country of residence and check any Devpost eligibility terms shown at registration. |
| E4 | "Participants may enter individually or in teams of up to 4 members. Each participant may join only one team and contribute to one submitted entry, and all team members must be listed on the Devpost submission before the deadline." (S2) | Team size 1–4; one entry per person; complete team list on Devpost. | **Unverified / not yet satisfied** | Git authors are `ZJoker10` and `Zeyad Kandil` (merge commit); this is not proof of team membership. | Entrant must decide individual vs team, list every member on Devpost, confirm nobody is on another entry, and keep repository contributor roles accurate. |
| E5 | "Original Build Window & Disclosure: All core application code, agent/orchestration logic, prompts, and creative assets must be built during the active submission window ending December 31, 2026." (S2) | Core code, orchestration, prompts, and assets must be built between the start and end of the submission period. | **Partially evidenced — clarification recommended** | See Section 6. Git history through code HEAD `381c800` contains 47 commits, all authored and committed 2026-12-24T12:17:34+01:00 through 2026-12-26T01:18:48+01:00, inside the 2026-12-01 10:30 IST → 2026-12-31 20:45 IST window (S3); documentation commits follow on 2026-12-26. First commit `c1a663e` is the initial scaffold; earliest README already says "built for the Zyrelyx Global AI Hackathon". | The task brief mentions an earlier hackathon/demo history. Git shows no pre-December commit, but it cannot prove that no earlier code, prompts, demo assets, or prior-hackathon submission exists outside this repository. If any core work predates 2026-12-01 or was submitted elsewhere, ask the organizer whether it is eligible and disclose it. Never rewrite history. |
| E6 | "Existing open-source libraries, frameworks, public APIs, pre-trained foundation models, and starter templates are allowed, provided all third-party components and external code are clearly credited and disclosed in your repository and Devpost submission." (S2) | Every third-party component must be credited in both places. | **Pending Devpost disclosure** | README dependency/model table + [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) §5 attribution list and MIT license (`LICENSE`); prompts and four CS 210 lectures are in-repo. | Paste the "Built With" list and original-lecture self-attestation into Devpost; confirm transitive dependency naming if required. |
| E7 | "Plagiarism, submitting pre-existing commercial products as new builds, fabricating benchmarks/metrics or demo results, tampering with submissions, or harassment will result in immediate disqualification." (S2) | No plagiarism, no passing off pre-existing commercial work as new, no invented results, no tampering. | **Met in repo (subject to entrant confirmation)** | Code is MIT-licensed; no copied third-party application code identified; live measurements in README are labeled local/live with dates; the synthetic evaluation suite will label its fake-provider results as synthetic. | Entrant must confirm the work is original, prior-hackathon history is disclosed if relevant, and every metric shown in the Devpost text is traceable to this repo or a live run. Do not present synthetic results as live model accuracy. |
| E8 | "Participants retain full ownership and intellectual property rights... grant Zyrelyx a non-exclusive, royalty-free license to showcase..." (S2) | Entrant keeps IP; submitting grants showcase rights. | **N/A until submission** | MIT license in repo. | Entrant accepts terms on Devpost. |

## 3. Submission deliverables

| ID | Official requirement (source) | Exact meaning | Study Copilot status | Evidence | Missing evidence / action |
|---|---|---|---|---|---|
| D1 | "Working Build & Live Deployment: A functional AI agent, multi-agent orchestration system, or autonomous application deployed to a live or inspectable environment, not just slide decks, static mockups, or basic prompt wrappers." (S1) | Judges can open and run the system. | **Met (deployment verified; live LLM E2E pending)** | Live URL serves `381c800` (pushed to `main` and `competition/zyrelyx`; `/health` and `/healthz` returned `build: 381c800fd2370552d4507a07accc615645ff89fa` at 2026-12-26 00:22 UTC; root 200; `/static/app.js` contains new truthful-UI labels; fresh `/api/state` is empty-first with 50 MB upload limit). Earlier live probe/ask on a fresh workspace reported `primary_model: openai/gpt-oss-20b`, `fallback_used: false`; no live-Groq E2E was rerun on `381c800`. | Run a fresh incognito live E2E on `381c800` as quota allows and verify which Groq model Render actually uses. Free-tier SQLite disk is ephemeral; cold start can take about a minute. |
| D2 | "Source Code / Repository Access: Clean, modular source code or technical architecture documentation so judges can inspect how models, tools, APIs, and state/memory layers are wired together." (S1) | Public/inspectable repo with README and architecture. | **Met through `a7adb01`; latest local fixes need approved push** | `https://github.com/ZJoker10/study-copilot` is public, MIT, default branch `main`; `origin/main` and `origin/competition/zyrelyx` are at `a7adb01`; `docs/ARCHITECTURE.md` has Mermaid diagrams, contracts, data model, security, and limits; README links it. | Push local commits `508bed2`, `49da1d5`, and audit-doc refresh to GitHub (without history rewrite or tag move). |
| D3 | "Technical Walkthrough Video: A focused demo video showing the system running end-to-end, handling inputs/tools, and demonstrating real workflow execution." (S1); Resources: YouTube/Vimeo video "Public or Unlisted (not Private)" and within the "2–4 minute target" (S4). | Recorded live walkthrough, public/unlisted, 2–4 minutes. | **Not met** | Final script in [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md); existing screenshots in `docs/`. | Deploy the approved build, record the 3-minute walkthrough, upload as Public/Unlisted, put the link in Devpost, and verify logged-out playback. |
| D4 | "Architecture & Setup Summary: A concise write-up explaining the system design, model/tool integrations, error/edge-case handling, and how to test or run the project." (S1) | Written architecture/setup summary on Devpost and/or README. | **Met in local competition docs; Devpost copy pending** | README setup/agents/env/tests/limitations refreshed; [ARCHITECTURE.md](ARCHITECTURE.md), [COMPETITION_PITCH.md](COMPETITION_PITCH.md), and [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) contain Devpost-ready material; older docs marked archived. | Paste the final summary/links into Devpost before the deadline. |
| D5 | "publish a complete project submission on Devpost before December 31, 2026" (S1); incomplete submissions "may be disqualified" (S2). | Submit every required field/link/media before deadline. | **Not met** | No Devpost submission artifact in repo. | Complete `docs/SUBMISSION_CHECKLIST.md`, publish before 2026-12-31 20:45 IST (10:15 EST), and save confirmation. |

## 4. Schedule and judging

| ID | Official statement (source) | Meaning | Status / action |
|---|---|---|---|
| T1 | Submissions: December 01 at 10:30am IST → December 31 at 8:45pm IST (S3; metadata: 2026-12-01T00:00:00-05:00 → 2026-12-31T10:15:00-05:00). | Hard deadline. | Work must be submitted before 2026-12-31 20:45 IST / 15:15 UTC / 10:15 EST. Research date 2026-12-25 leaves six days. |
| T2 | Judging: January 01 9:00am IST → January 08 5:00pm IST; Winners: January 09 9:00am IST (S3). | Asynchronous review of repo, live app, traces, video. | No action beyond making the repo and live app judge-friendly. |
| T3 | "Incomplete submissions or entries missing required links, repositories, or media after the deadline may be disqualified, and all judging scores and final award decisions are final." (S2) | Check every link before submitting. | Use the submission checklist. |

## 5. Judging rubric and qualitative expectations

| ID | Criterion / expectation (source) | What judges look for (S1) | Current gap/action |
|---|---|---|---|
| J1 | **Technical Architecture & Engineering Depth — 35%** (S1) | System design, multi-agent orchestration logic, tool-use reliability, state/memory management, latency optimization, code quality; production-grade engineering rather than a thin API wrapper. | Genuine but lightweight multi-agent pipeline; orchestration is explicit code, not a framework. Gaps: traces are human-action strings rather than structured lifecycle events; verification is whole-answer rather than claim-mapped; planner rounding can exceed its stated budget. Fix these first. |
| J2 | **Innovation & Originality — 25%** (S1) | Novel approach, creative autonomous workflow, differentiation from market tools, genuinely new agentic patterns or technical capability. | Defensible differentiation is the **evidence gate that withholds/rejects educational output and grades**. NotebookLM-style products do not make unverified output unavailable. Do not claim the concepts of citations, RAG, or LLM judges are unprecedented. |
| J3 | **Real-World Utility & Scalability — 25%** (S1) | Practical impact, commercial viability, security/guardrail readiness, scaling to production/enterprise workloads. | Useful student workflow. Limitations: anonymous cookie workspaces, ephemeral SQLite/uploads on Render free tier, in-memory per-process rate limits, keyword-only retrieval, no OCR, no accounts. Must be stated honestly. |
| J4 | **Execution & Demo Clarity — 15%** (S1) | Completeness of working prototype, UX, documentation clarity, live deployment and walkthrough quality. | Strong empty-first UI, fact-checker, screenshots and existing demo docs. Missing final competition video, architecture doc, evaluation report, and final end-to-end rehearsal. |
| Q1 | "Autonomous & Multi-Agent Execution: Working deployed systems with clean, modular codebases that go well beyond mockups, static UIs, or unverified claims." (S1) | Real agents with distinct responsibilities and an inspectable trace. | Retrieval, Quiz, Verifier, Planner, Orchestrator have distinct code paths. Trace needs structured event types and metadata to make this legible at a glance. |
| Q2 | "Resilient Tooling, State & Orchestration: Thoughtful agent routing, structured outputs, memory/context handling, tool execution, and explicit guardrails for failures, latency, rate limits, and edge cases." (S1) | Structured contracts, bounded retries/fallback, explicit failure states, safe state. | Already has Pydantic schemas, one repair, Groq fallback on persistent 429, run records, rate limits, upload validation, prompt-injection wrapping. Gaps: no explicit run deadline enforcement, coarse rate-limit identity behind proxy, schema-validated but not course-scoped citations. |
| Q3 | "Real-World Leverage: Systems that solve concrete operational, developer, or enterprise bottlenecks with measurable reliability." (S1) | Measurable evidence, not adjectives. | **Improved:** 92 passing tests plus deterministic offline evaluation suite (`tests/evaluation/`: 8 scenarios, 36/36 checks) and [EVALUATION.md](EVALUATION.md), explicitly labeled synthetic guardrails. Small-sample local real-Groq observations are reported separately with model/date/timings; live-model accuracy is not claimed, and free-tier 429 waits are disclosed as a residual risk. |
| Q4 | "Crisp Technical Proof: Clear architecture documentation paired with a focused walkthrough showing real end-to-end execution." (S1) | Documentation + video + visible trace. | Architecture doc, pitch, final demo script, README links, and structured trace complete in repo; video recording/upload pending final deployment. |
| R1 | Pre-submission checks: test live link in incognito/private window; repo public with working README; video Public/Unlisted, 2–4 min; double-check environment variables (S4). | Operational readiness. | Repo public and README present. Still to do: fresh incognito run, video upload, Devpost env/link checks. |

## 6. Git-history and development-window analysis

Commands used (read-only):

```bash
git log --reverse --date=iso-strict --pretty=format:'%h | %ad | %an | %s'
git log --since='2026-12-01' --until='2026-12-31T23:59:59' --date=short --pretty=format:'%h %ad %s' --stat
git show -s --format='commit=%H%nauthor=%an <%ae>%nauthored=%aI%ncommitted=%cI%nsubject=%s' c1a663e
git reflog --date=iso-strict
git log --all --reverse --date=iso-strict --pretty=format:'%h | %ad | %d | %s'
```

Findings:

- The repository has **45 commits** reachable from code HEAD `49da1d5`, from `c1a663e` (2026-12-24T12:17:34+01:00) to `49da1d5` (2026-12-26T00:04:33+01:00). All authored and committed timestamps fall inside the submission window; audit-doc commits add to this after `49da1d5` on 2026-12-26.
- The initial commit is not a hello-world placeholder: it already contains the core scaffold (`app/config.py`, `contracts.py`, `db.py`, `llm/`, `pdfutil.py`, `prompts.py`, `textutil.py`, and 494 lines of `tests/test_core.py`). That is consistent with a fast build on 2026-12-24, but it also means Git alone cannot tell us whether the scaffold was written elsewhere first.
- Reflog, branches, and tags show only work dated 2026-12-24 through 2026-12-26, including `v1.0-submission` (moved to `8a92a46` before this competition pass), `backup-before-final` (`4895e79`), and feature branches `y2k-design`, `final-submission`, and `feat/notebook-studio`. No earlier release tag or pre-December commit exists.
- **Remote/live state (2026-12-26):** `origin/main` and `origin/competition/zyrelyx` are at `a7adb01`, deployed on Render; local `competition/zyrelyx` is `49da1d5` plus audit-doc refresh. No force-push, history rewrite, or tag move has occurred.
- The earliest README (`0ecb19e`, 2026-12-24) already identifies the target as the Zyrelyx Global AI Hackathon.
- **Unresolved risk:** the task brief states the project has an earlier hackathon/demo history. If that history includes any core code, prompts, or assets created before 2026-12-01, or a prior submission whose rules conflict with Zyrelyx's original-build or one-entry rules, eligibility must be confirmed with the organizer. The repository itself must not be rewritten to hide it.

Components by history:

| Component | First committed | Built inside window? | Evidence |
|---|---|---|---|
| Core contracts, SQLite schema, prompts, config, PDF/text utilities, Gemini/Fake providers | `c1a663e` 2026-12-24 | Yes (git) | Initial scaffold commit |
| FTS5-only retrieval | `81eb6f5` 2026-12-24 | Yes | Commit diff |
| Verifier, Quiz, Planner agents | `3ee381d` 2026-12-24 | Yes | Commit diff |
| Orchestrator, FastAPI API, static UI | `231f54d`, `f2d15d9` 2026-12-24 | Yes | Commit diffs |
| CS 210 demo bundle and four lecture PDFs | `1a9a8c8` 2026-12-24 | Yes | `seed/demo_course.json`, `scripts/build_demo_course.py` |
| User courses and uploads | `000b523` 2026-12-24 | Yes | Commit diff |
| Study guide PDF export, async run progress | `369b0f8`, `6be5fb5` 2026-12-25 | Yes | Commit diffs |
| Groq fallback model, empty-first lifecycle, stale-cookie fix | `81063a6` 2026-12-25 | Yes | Commit diff |
| Competition docs, evaluation suite, structured traces, verification hardening | This branch | Yes | Working branch commits |

External services and models used (all disclosed in README): FastAPI, Uvicorn, httpx, Pydantic, pypdf, python-multipart, reportlab, pytest, ruff, SQLite/FTS5, Groq API (`openai/gpt-oss-120b` declared default in code/`render.yaml`, fallback `openai/gpt-oss-20b`; live responses on 2026-12-25–26 reported `openai/gpt-oss-20b` as primary, so verify Render env before disclosing), Google Gemini API as an optional provider (`gemini-3.5-flash-lite` default), Render hosting, GitHub Actions. No embeddings model, vector database, or LangGraph-style agent framework is used.

## 7. Ambiguities to raise with the organizer

1. **Prior hackathon/demo history vs. original-build window.** State the actual earlier dates and what existed, attach the Git log, and ask whether the Zyrelyx entry is eligible if all core code in this repo was committed 2026-12-24–25 but an earlier demo existed.
2. **Student-only eligibility vs. rules page.** The overview restricts entry to students; the rules page does not mention student status, and a public forum question from an independent builder was unanswered. Confirm the entrant's status.
3. **Multi-submission.** A public forum question asked whether the same project may be submitted to another hackathon; no organizer answer was visible. The rules prohibit pre-existing commercial products, not explicitly multi-submission, but do not assume.
4. **Attribution wording on Devpost.** Ask whether the README table plus a Devpost "Built With" list is sufficient disclosure for APIs, models, and open-source libraries.

Do not state or imply organizer approval unless a written reply is saved.
