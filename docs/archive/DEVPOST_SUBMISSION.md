# Study Copilot — Devpost Submission

> **Historical archive — Zyrelyx Global AI Hackathon 2026, not active ForgeHacks December 2026 material.** See [README.md](README.md) in this folder for the active ForgeHacks documentation. Links to removed competition-era docs are not maintained.

**Event:** Zyrelyx Global AI Hackathon 2026<br>
**Prepared:** 2026-12-26<br>
**Status:** Copy-paste-ready submission narrative and field copy. The live app and walkthrough video have been verified publicly accessible; complete the remaining manual items in [`DEVPOST_FINAL_CHECKLIST.md`](DEVPOST_FINAL_CHECKLIST.md) (team fields, eligibility confirmation, screenshot upload, final logged-out spot-check) before submitting.

> **Verified live state at 2026-12-26 11:41 UTC:** `GET /health` returned HTTP 200 with `status: ok`, `version: 1.0.0`, and `build: 758391c93271675ee7cdd784cd59b041d925fb17`; `GET /` returned HTTP 200 (16,542 bytes); a fresh-cookie `GET /api/state` returned the empty-first state (`empty: true`, `needs_upload: true`, 0 documents, 0 examples). `758391c` is documentation-only on top of code/test commit `381c800` (`git diff 381c800..758391c -- app tests render.yaml` is empty). The fresh live E2E evidence described below was collected earlier on deployed build `373a050` (same application/test code as `381c800`).
>
> **Walkthrough video (verified 2026-12-26 11:35–11:41 UTC):** `https://youtu.be/UOUmSUlr9lo` is **publicly playable when checked logged out**. The YouTube watch page returned HTTP 200 with `playabilityStatus: OK`, `playableInEmbed: true`, `isPrivate: false`, and `isUnlisted: false`; oEmbed returned HTTP 200 with title `Study Copilot — Evidence-Gated AI Study Assistant | Live Hackathon Demo`, channel `Zeyad Kandil`, and 134 s reported duration (the local file is 133.6 s); the thumbnail returned HTTP 200. Recheck logged-out playback once more immediately before submitting.
>
> **Eligibility:** The entrant states eligibility has been resolved. This document does not quote or claim any organizer approval; retain your own eligibility records.

---

## Submission fields at a glance

| Devpost field | Copy-paste value |
|---|---|
| **Project name** | Study Copilot |
| **Tagline** | Evidence-Gated AI Study Assistant |
| **Elevator pitch / central message** | Study Copilot is an evidence-gated learning workspace where AI-generated educational content must earn the right to be presented through source-based verification. |
| **Short description** | Study Copilot turns lecture PDFs into verified answers, checked practice quizzes and grading, an adaptive study plan, and a printable study guide. Unsupported answers are withheld, bad quiz questions are dropped, and rejected grades are never saved. |
| **Live app** | https://study-copilot-xd5s.onrender.com/ |
| **Source code** | https://github.com/ZJoker10/study-copilot (MIT) |
| **Walkthrough video** | https://youtu.be/UOUmSUlr9lo — public/playable logged out (verified 2026-12-26 11:35–11:41 UTC) |
| **Built With** | Python, FastAPI, Uvicorn, httpx, Pydantic, pypdf, python-multipart, reportlab, SQLite, SQLite FTS5, Groq API, optional Google Gemini API, Google Fonts, Render, GitHub Actions, pytest, Ruff |
| **Team / members** | `[Complete in Devpost: enter solo or list every member]` |

---

## Full submission narrative

### A. Title

**Study Copilot**

### B. Tagline

**Evidence-Gated AI Study Assistant**

### C. Inspiration

Students already have the raw material for exam prep: lecture PDFs, slides, and problem sets. What they often lack is a reliable way to turn those sources into answers they can trust, practice that tests real understanding, and a study plan that responds to mistakes. Generic chat assistants are optimized to produce a fluent response. Exam prep needs a different default: when the notes do not support a claim, the useful response is not a confident guess. It is a refusal with a pointer to the page that deserves another look.

That gap shaped Study Copilot. The project asks a practical question: can an AI study assistant treat source verification as a gate that generated content must pass before it is shown, saved, or used to change a plan? The result is an evidence-gated learning workspace built around lecture PDFs, checked quizzes and grading, and a study plan that moves only after verified evidence of what a student missed.

### D. What it does

Study Copilot is an evidence-gated learning workspace where AI-generated educational content must earn the right to be presented through source-based verification.

It starts empty, with **Upload your PDF** and **Try the demo course** — the demo never auto-loads. From there, a student can run a complete study loop:

1. **Start from real sources.** Students can open an original four-lecture CS 210 demo course or create a course and upload text-based lecture PDFs. Uploads are validated for `%PDF` magic bytes, size (up to 50 MB), encryption, page count (up to 100 pages), and extractable text. Scanned PDFs without a text layer are rejected with a clear error rather than silently accepted.
2. **Ask questions and inspect the evidence.** Questions retrieve page-aware chunks from the active course. A verified answer carries numbered citations. Hovering or tapping a citation previews the quoted sentence; clicking it opens the exact source page with the quote highlighted. If an answer cannot clear verification after a bounded repair, it is withheld with pages to read and rephrasing tips instead of showing unverified text.
3. **Practice with checked grading.** Study Copilot generates short-answer quizzes with rubrics and citations. A student can answer a question and receive a score, a **GRADE VERIFIED** stamp, the rubric points missed, and where to read. The UI is explicit about scope: “This checks the grading, not whether your answer was right.” A rejected grade is withheld, not saved, and does not change mastery or the study plan.
4. **Follow an adaptive plan.** The planner allocates exactly 60 minutes per day across 1–14 days using mastery-weighted topic allocation. After a verified quiz grade, it writes a new plan version with signed minute changes and plain-English reasons under **What moved after the quiz**.
5. **Export a study guide.** A deterministic PDF combines the stored verified summary, checked quotes, topic-matched source excerpts, mastery, plan, sources, and practice questions with an answer key. It makes no additional LLM calls.
6. **See how it was checked.** A structured trace card sits first in the Study tools pane and expands during a run. It shows handoffs, statuses, latencies, retries, rejection and repair details, and model metadata. A cached demo answer is labeled as cached with no fresh model or verifier call.
7. **Test the gate directly.** **Test the fact-checker** sends a deliberately false claim about Dijkstra’s algorithm with a real quoted sentence from Lecture 4, page 4, through the same verification pipeline as a real answer. The quote is genuinely on the page, so the deterministic quote check passes; the independent judge catches that the quote contradicts the claim and shows **REJECTED**. No natural generation failure is staged.

### E. How we built it

Study Copilot is a single FastAPI service with a static vanilla HTML/CSS/JS frontend and SQLite in WAL mode. Keeping the stack small made the important parts — routing, persistence, retries, and the evidence gate — explicit and testable.

**Explicit multi-role pipeline.** The five code-level agent roles plus the study-guide exporter are plain Python modules, not an agent framework:

| Role | Responsibility |
|---|---|
| **Orchestrator** (`app/services.py`) | Runs workflows, persists run records and structured trace events, manages workspaces and courses, uploads, async polling, deadlines, rate limits, and the bounded demo cache. |
| **Retrieval** (`app/agents/retrieval.py`) | FTS5 BM25 keyword search over page-aware chunks with a LIKE fallback, active-course isolation, and untrusted-source wrapping. No embeddings are used in retrieval. |
| **Quiz** (`app/agents/quiz.py`) | Drafts quiz questions and rubrics with citations, repairs rejected drafts once, and drafts grades and repairs using Pydantic-validated structured output. |
| **Verifier** (`app/agents/verifier.py`) | Performs normalized verbatim quote-on-page checks, course-scope checks, claim-to-citation checks, and rubric arithmetic checks before calling a fresh-context LLM judge. Persists verification evidence for accepted grades. |
| **Planner** (`app/agents/planner.py`) | Pure Python 60-minute-per-day allocation with weakness weighting, largest-remainder rounding, deterministic tie-breaking, versioned plan changes, and plain-English explanations. No LLM calls. |
| **Study guide exporter** (`app/export.py`) | Builds a deterministic reportlab PDF from stored verified data. No LLM calls. |

LLM output is parsed into Pydantic contracts at the boundary. Source text is treated as untrusted data and wrapped in escaped source blocks so instructions embedded inside a PDF are not treated as trusted instructions.

**Model and provider gateway.** The app supports Groq through direct REST calls with strict JSON-schema structured output, bounded retries, and a fallback model; an optional env-switchable Gemini provider; and a queue-based deterministic Fake provider used for offline tests and synthetic guardrail evaluation.

The deployed live E2E trace reported **`openai/gpt-oss-20b`** as the model actually used. The checked-in `render.yaml` declares `openai/gpt-oss-120b` with `openai/gpt-oss-20b` as fallback; the Render dashboard environment was not inspected, so the submission discloses the observed live model rather than guessing why it differs. The live walkthrough shows this observed model in its banner and trace. The optional Gemini provider was not used for the live demo.

**State, safety, and operations.**

- Anonymous HttpOnly-cookie workspaces isolate courses, documents, pages, quizzes, runs, and plans. Data-access queries are workspace-scoped.
- Grade persistence writes mastery, the new plan version and change record, the saved answer, and the serialized result in one `BEGIN IMMEDIATE` SQLite transaction. A failure rolls back all of it.
- `/api/grade` accepts optional `submission_id` or `Idempotency-Key` values. Replays return the stored verified result with `duplicate: true` without a new model call, mastery update, or plan change.
- Async runs let the UI show live progress and trace events while waiting. A wall-clock `RUN_DEADLINE_S` deadline fails runs closed with a persisted error.
- Demo ask and probe results use a bounded LRU cache shared across demo workspaces and are clearly labeled cached. Quizzes are not shared-cached because they persist workspace-owned IDs.
- The HTTP boundary adds CSP and security headers, an Origin check on mutating requests, upload validation, and rate limits. Unexpected exceptions are logged server-side while API responses and persisted runs return only `An internal error occurred.`
- Existing databases receive additive migrations, including structured trace columns and `answers.verification_json`.
- `/health` and `/healthz` expose a sanitized build identifier from environment commit variables for deployment verification without leaking configuration.

### F. The innovation: the Evidence Gate

The strongest differentiator is not that Study Copilot retrieves PDF chunks or attaches citations. It is that verification decides whether a generated artifact becomes visible or persistent. The system does not merely warn about a bad answer; it changes the product’s behavior.

| Gate stage | What it checks | What happens on failure |
|---|---|---|
| **1. Contract validation** | Structured output matches the expected Pydantic contract. | Invalid output is handled as a typed provider failure and never shown as verified content. |
| **2. Deterministic checks** | The cited quote appears verbatim on the cited page after normalization; the document belongs to the active course; answer claims map to valid citations; grade rubric indices, duplicates, ranges, and point arithmetic are valid. | The LLM judge is skipped. The workflow moves directly to bounded repair or fail-closed handling. |
| **3. Fresh-context LLM judge** | A separate model call checks whether the cited source actually supports the answer claim, quiz question, or grade feedback. | The draft is rejected and moves to repair or fail-closed handling. |
| **4. Bounded repair** | Answers and grades get at most one repair (`VERIFY_MAX_ATTEMPTS=2`). Each rejected quiz draft gets its own one repair and must pass the full gate again. | No unbounded retry loop. Leftovers are dropped or withheld. |
| **5. Visible disposition** | Accepted output is shown or saved with evidence and trace metadata. | Unsupported answers are withheld with pages to read; rejected quiz questions are dropped and a quiz is withheld if fewer than the minimum verified questions survive; rejected grades are not saved and do not change mastery or the plan. |

Two boundaries are deliberately explicit:

- **Course summaries use deterministic checks only** — verbatim quote-on-page citations, length, and course scope — with no LLM judge and no repair. Reflecting that, the UI labels them **“Cited quotes checked verbatim,”** not semantically verified.
- **The fact-checker probe** runs the deterministic quote check plus one judge call and no repair. It uses a real quote with a deliberately false claim, so the probe demonstrates the judgment layer rather than a pre-broken citation.

**What this claim does and does not mean.** Deterministic checks prove that a quoted string exists on the cited page and belongs to the course; they do not prove semantic entailment. Semantic support is the fresh-context LLM judge’s job, and the judge is model-dependent: it can miss an unsupported claim or over-reject a valid repair. Grading is fail-closed for mechanical and judge-detected errors, not a guarantee of human-equivalent grading. Course summaries are not semantically judged. The system is designed to make unsupported output harder to present and to make every acceptance, rejection, repair, and withholding decision inspectable and testable — not to claim perfect accuracy or “zero hallucinations.”

### G. Challenges we ran into

**Keeping verification intact on a free-tier model budget.** Groq’s free tier exposed an 8,000 tokens-per-minute budget during testing. A multi-call quiz consumed the rolling window and forced a real ~62-second wait before the live grade could run. We kept the verifier in the loop instead of removing it to make the demo faster. We added bounded retries with friendly typed errors, async runs with live progress, a wall-clock run deadline, and clearly labeled demo caching for repeated demo asks and probes. The final walkthrough records the real wait and the trace instead of editing it out.

**Making fail-closed behavior durable, not cosmetic.** A grade touches several pieces of state: mastery, the plan version, the plan explanation, the saved answer, and the returned verification evidence. A partial write could leave a score saved while the plan fails to update, or let a retry double-count. We moved all of it into one `BEGIN IMMEDIATE` transaction, added rollback coverage, and added optional idempotency keys so retrying the same submission returns the stored result with `duplicate: true` and no new model call.

**Making quiz repair complete.** One rejected draft should not sink a whole quiz, so each rejected draft gets one repair. But a repaired draft cannot receive a lighter check than the original. Repaired questions now re-enter the full batch gate — deterministic checks plus the judge — and are included only if they pass. If fewer than the minimum verified questions survive, the quiz is withheld; if a quiz has fewer questions than requested, the UI says so.

**Keeping every label truthful.** The first UI copy over-claimed semantic checking for summaries. We changed the badge to **“Cited quotes checked verbatim,”** added explicit cached-demo labeling, added the grading scope note, corrected the loading estimate for busy free-tier calls, and disclosed that reloading restores only the latest quiz and that answering again saves a new mastery attempt. Trust is partly a copywriting problem: the interface should not imply more verification than actually ran.

**Disclosing deployment reality.** Live traces on the deployed service reported `openai/gpt-oss-20b` while `render.yaml` declared `openai/gpt-oss-120b` with a 20b fallback. Production configuration was not changed during this pass. The submission reports the model actually observed in the trace and notes that the Render environment was not inspected.

**Proving rejection without staging a fake failure.** It would be easy to show a citation error, but that would only exercise the deterministic check. The fact-checker uses a real quote from the demo notes with a deliberately false claim. The quote check passes; the judge rejects the contradiction. The live E2E separately exercises genuine generation, repair, grading, and persistence on the deployed app.

### H. Accomplishments we're proud of

**Measured evidence, kept in its proper scope:**

| Evidence | Result | What it covers |
|---|---|---|
| **Automated test suite** | **98 passed**; Ruff clean; JavaScript syntax check clean; GitHub Actions successful for code commit `381c800` (run `51869864943`) | Local code and test commit `381c800` (application/test code unchanged in later docs commits). Includes contracts, migrations, FTS retrieval, verifier gates, planner budgets, API workflows, uploads, provider fallback, per-draft quiz repair, async runs, security, UI truthfulness, atomic grade rollback/idempotency, and the evaluation wrapper. |
| **Deterministic guardrail evaluation** | **36 / 36 checks across 8 scenarios**; JSON and Markdown reports reproduced byte-for-byte | Offline, synthetic checks using `FakeLLMProvider` against real service, SQLite, verifier, and planner code. This measures guardrail and workflow invariants — **not live-model accuracy or latency**. |
| **Local real-lecture-PDF browser E2E** | Passed on desktop and mobile with a source-driven Fake provider; no console, page, network, or HTTP errors | Real lecture PDFs uploaded through the UI, verified summary, cited answer with highlighted source, quiz and two `GRADE VERIFIED` answers, plan v2, persisted quiz reload, a second PDF, and labeled demo cache reuse. Local Fake provider, not live Groq. |
| **Fresh incognito live E2E on the deployed app** | Passed on deployed build `373a050` (application/test code `381c800`), 2026-12-26 00:36–00:38 UTC; observed live model **`openai/gpt-oss-20b`**; **0 console errors, 0 page errors, 0 failed requests, 0 HTTP ≥ 400** | One real live demo-course run: empty-first, demo activation, fact-checker REJECTED, grounded answer VERIFIED with source highlight, checked 2-question quiz, deliberately wrong answer graded `0 / 6 · GRADE VERIFIED` with one rejected-and-repaired draft, plan v2, study-guide PDF, reset. Small-sample demonstration, not a benchmark. |
| **Narrated live walkthrough** | **2:13.6**, H.264 1440×1000, 25 fps, AAC narration; unedited real-time live capture plus a 5-second closing evidence card | Recorded from the live session above with a persistent banner showing the URL, fresh-incognito run, build `373a050`, and observed model `openai/gpt-oss-20b`. Synthesized voiceover narrates only visible actions. Public on YouTube at https://youtu.be/UOUmSUlr9lo; logged-out public/playable metadata verified on 2026-12-26. |

The live E2E sequence in detail: the fact-checker rejected the deliberately false claim in **1.425 s** (`Checked · 5 steps · 1 rejected`); the grounded question *“What edge weights does Dijkstra’s algorithm require?”* was **VERIFIED** in **1.910 s** with citations `[1] Lecture 4, p. 4` and `[2] Lecture 4, p. 3`; the two-question quiz was checked in **12.408 s**; a deliberately wrong answer received **0 / 6 · GRADE VERIFIED** in **18.687 s** after a real ~62-second free-tier token-window wait and one rejected-and-repaired grader draft; the study plan advanced to version 2 with signed minute deltas; a 6,708-byte study-guide PDF downloaded; and **Reset workspace** returned to the empty-first screen.

Beyond the numbers, the project now has a complete evidence-first loop from PDF to answer, practice, feedback, plan, and export; a verifier that withholds, drops, or refuses to persist unsupported output; structured traces that make the gate legible; and documentation that clearly separates deterministic tests, Fake-provider browser tests, synthetic evaluation, and live-model observations.

### I. What we learned

**A guardrail has to change what the product does.** Prompt instructions alone cannot guarantee that unverified content stays hidden. The useful design pattern was to make the verifier a gate in the workflow: accepted output becomes visible or persistent; rejected output does not.

**“The quote exists” and “the quote supports the claim” are different claims.** We separated deterministic checks from semantic judgment and labeled each layer honestly. That also forced us to fix UI copy that implied more checking than the summary workflow actually performed.

**Bounded repair is a product decision.** One repair recovers genuine formatting or citation mistakes without creating infinite loops, runaway cost, or an endless spinner. A hard stop with a useful “pages to read” response is better than showing something unverified.

**Persistence is part of AI reliability.** Scores, mastery, and study plans are multi-table state. Atomic transactions, rollback behavior, and idempotent submission replay matter as much as model choice when a student or judge clicks a button twice.

**Small, scoped evidence beats inflated claims.** “98 tests passed,” “36/36 synthetic guardrail checks,” and a 128-second live demo-course E2E mean specific things. Keeping their scopes explicit — synthetic is not live accuracy; a local Fake-provider upload test is not a live-model upload test; one demo run is not a benchmark — made the project easier to review and easier to improve.

**Observability earns trust.** Showing steps, latency, model metadata, rejection reasons, and repair attempts turns “trust us” into something a judge, student, or developer can inspect.

### J. What's next for Study Copilot

These are future steps, not claims about the current build:

1. **Production persistence and orchestration.** Move from Render’s ephemeral free-tier disk to a managed database and object storage, a durable job queue with user-triggered cancellation, shared rate limiting and cache, and accounts with retention controls.
2. **Broader source coverage.** Add OCR for scanned PDFs and hybrid/embedding retrieval behind the same evidence gate. The current retrieval path is FTS5 keyword search only.
3. **Stronger verification and evaluation.** Extend semantic verification to course summaries, explore cross-document claim coverage, and publish a larger live-model evaluation with prompts, raw outputs, and human-graded rubrics so judge behavior and over-rejection rates can be measured rather than assumed.
4. **Richer learning loops.** Add more question types, spaced review, and finer day-by-day personalization while keeping plan changes driven by verified performance.
5. **Operational hardening.** Align the deployment configuration and checks with the model intended for production, add retention cleanup and load testing, and document incident paths for provider outages and quota exhaustion.

---

## Try it out and suggested judge journey

**Live app:** https://study-copilot-xd5s.onrender.com/

On Render’s free tier the service may need up to about a minute to wake. If a model call is busy, the UI shows live progress and trace updates; free-tier 429 pacing can take tens of seconds.

### 60-second proof: watch the fact-checker reject a false claim

1. Open the live app. It starts on an empty screen with **Upload your PDF** and **Try the demo course**; the demo does not auto-load.
2. Click **Try the demo course** (or click **Test the fact-checker**, which activates the demo automatically).
3. In the right-hand **Study tools** pane, click **Test the fact-checker**. It sends the deliberately false Dijkstra claim with a real quote from Lecture 4, page 4 through the same evidence pipeline as a real answer.
4. Read the **REJECTED** card. The quote check passed; the judge found the claim unsupported. Click citation **[1]** to open the exact source page with the sentence highlighted.
5. Under **How this was checked**, read the status line and open **Show full timeline** to see the handoffs and timings.

### 3-minute loop: ask, practice, adapt, export

1. In **Study chat**, click a suggested question or ask: *“What edge weights does Dijkstra’s algorithm require?”* Read the **VERIFIED** answer with numbered citations, click one to view the highlighted source page, and expand the trace.
2. In **Quiz**, choose **2** questions and click **Generate quiz**. Deliberately answer one incorrectly (for example, “Any weights work, including negative ones.”) and submit.
3. Expect a score such as **0 / 6**, a **GRADE VERIFIED** stamp, the scope note (“This checks the grading, not whether your answer was right.”), what was missing, where to read, and plan **v2** with signed minute changes under **What moved after the quiz**.
4. Review the updated **Study plan**, then click **Download summary PDF** in Study tools to download the deterministic study guide.
5. Click **Reset workspace** to return to the empty start screen. A repeated identical demo ask or probe may show **Checked · cached demo result (no fresh model or verifier call)**; that label is intentional. Reset clears the workspace and demo cache.

### Try your own PDF (optional)

Create a course in **Sources** and upload a text-based PDF (up to 50 MB, 100 pages, and 5 documents per course). Uploading from the empty screen or while the demo is active starts a course of your own and leaves the demo intact. Invalid files show an inline error. Scanned PDFs without extractable text are rejected rather than OCR’d. Do not upload confidential documents to the public free-tier deployment: its disk is ephemeral.

**Fact-checker note:** the probe always runs on the demo course. If a user course is active, the app switches to the demo course to run the probe; the uploaded course’s contents are untouched.

---

## Built With

Copy-paste list:

> Python, FastAPI, Uvicorn, httpx, Pydantic, pypdf, python-multipart, reportlab, SQLite, SQLite FTS5, Groq API, optional Google Gemini API, Google Fonts, Render, GitHub Actions, pytest, Ruff

| Component | Detail / role |
|---|---|
| Python 3.12 | Runtime |
| FastAPI 0.168.4 | HTTP API and static serving |
| Uvicorn 0.58.0 | ASGI server |
| httpx 0.29.0 | Direct REST calls to model providers |
| Pydantic 2.14.4 | Validated structured outputs |
| pypdf 7.4.2 | PDF text extraction |
| python-multipart 0.0.37 | Multipart uploads |
| reportlab | Demo PDF generation and deterministic study-guide export |
| SQLite + FTS5 | Persistence and keyword retrieval via Python stdlib |
| Groq API | Live LLM provider. Live E2E trace observed `openai/gpt-oss-20b`; `render.yaml` declares `openai/gpt-oss-120b` with `openai/gpt-oss-20b` fallback; Render environment not inspected. |
| Google Gemini API | Implemented optional env-switchable provider (`gemini-3.5-flash-lite` default); not used for the live demo. |
| Google Fonts | Nunito Sans, Space Mono, Press Start 2P |
| Render | Free-tier hosting |
| GitHub + GitHub Actions | Source hosting and CI |
| pytest, Ruff | Tests and linting |
| Original project assets | Prompts, UI, inline SVG icons, four CS 210 demo lectures (Markdown sources and generated PDFs), and application code are original work under the MIT License. |

Not used: an agent framework, vector database, embedding model in the retrieval path, OCR library, or frontend framework. `FakeLLMProvider` is a deterministic test-only provider, not a production model.

---

## How we tested

**Automated suite.** Local code commit `381c800`: `98 passed` with pytest; `ruff check` clean; `node --check app/static/app.js` clean. GitHub Actions runs `51869864943` for `381c800` and `51873522035` for docs commit `758391c` completed successfully.

**Deterministic evaluation.** `tests/evaluation/` runs eight scenarios and **36/36 checks** offline using `FakeLLMProvider` against the real service, SQLite schema, verifier, and planner code. A fresh run reproduced the committed `latest_report.json` and `latest_report.md` byte-for-byte. This is a synthetic guardrail evaluation: it checks invariants such as fail-closed withholding, citation tamper rejection, repair limits, quiz filtering, grade/plan rollback behavior, exact 60-minute planner budgets, workspace isolation, and zero model calls on a demo-cache hit. It is **not** a live-model accuracy, latency, or benchmark result. Details: [docs/EVALUATION.md](https://github.com/ZJoker10/study-copilot/blob/main/docs/EVALUATION.md).

**Browser tests with the Fake provider.** Local Playwright Chromium checks covered empty-first behavior, demo activation, fact-checker rejection, grounded answers with source highlighting, quiz and wrong-answer grading with plan changes, reset, and mobile tabs. A separate local E2E uploaded real lecture PDFs (`L07_linear_classifiers.pdf`, then `L12_ann.pdf`), verified a summary, asked and highlighted a cited source, generated and graded a 2-question quiz, reloaded the persisted quiz, and verified cached-demo labeling, with no console, page, network, or HTTP errors. This validates real PDF ingestion and browser wiring with a source-driven Fake provider; it is not live Groq quality evidence.

**Fresh incognito live E2E on the deployed app.** On 2026-12-26, 00:36–00:38 UTC, a fresh Playwright Chromium incognito context ran against the live Render deployment reporting build `373a050` (application/test code `381c800`). No request interception, staged responses, or Fake provider were used. The demo cache was cleared first. Results: probe **REJECTED** in 1.425 s; grounded ask **VERIFIED** in 1.910 s with highlighted citation; 2-question quiz checked in 12.408 s; deliberately wrong answer **0 / 6 · GRADE VERIFIED** in 18.687 s after one rejected-and-repaired draft and a real ~62-second free-tier token-window wait; plan **v2**; 6,708-byte study-guide PDF; reset to empty-first. Observed live model: `openai/gpt-oss-20b`. Zero console errors, page errors, failed requests, or HTTP ≥ 400 responses. Raw log: [docs/evidence/live_walkthrough_2026-12-26.json](https://github.com/ZJoker10/study-copilot/blob/main/docs/evidence/live_walkthrough_2026-12-26.json); report: [docs/LIVE_E2E_2026-12-26.md](https://github.com/ZJoker10/study-copilot/blob/main/docs/LIVE_E2E_2026-12-26.md). This is a small-sample demonstration on the demo course, not a benchmark; uploaded-PDF flows were not re-run live on the deployed build.

**Harness scope.** The automated tests additionally exercise atomic grade rollback and idempotent replay, full-gate quiz repair, sanitized errors, safe `/health` build IDs, async deadlines, bounded cache behavior, security headers/CSP, cross-origin rejection, upload validation, migrations, and UI copy/truthfulness. The full local run and inspection details are in [docs/OVERNIGHT_FINAL_AUDIT.md](https://github.com/ZJoker10/study-copilot/blob/main/docs/OVERNIGHT_FINAL_AUDIT.md).

---

## Limitations and honest scope

- **Free-tier hosting:** Render’s free tier uses ephemeral disk; uploads, workspace state, and the SQLite database are wiped on restart or redeploy. Cold starts can take about a minute.
- **Prototype identity and scale:** workspaces are anonymous HttpOnly cookies with in-process rate limits; there are no accounts, payments, or long-term storage. Do not upload confidential documents. The worker pool (`MAX_WORKERS=2`), cache, and rate-limit buckets are process-local, so the current build is a single-process prototype.
- **Retrieval:** FTS5 keyword search only; no embeddings, hybrid search, or OCR. Questions must share useful terms with the notes, and scanned PDFs are rejected.
- **Verification limits:** quote-on-page checks are deterministic, but semantic support depends on an LLM judge that can make mistakes, including over-rejecting valid repaired content. Course summaries use deterministic quote/length/scope checks only. Grades are fail-closed for mechanical and judge-detected errors, not guaranteed human-equivalent grading.
- **Live evidence scope:** the deployed live E2E covered one demo-course flow (one probe, one ask, one 2-question quiz, one graded answer, plan, export, reset). It is a small sample, not an accuracy benchmark; uploaded-PDF behavior on the deployed build was covered only by the local Fake-provider browser test.
- **Free-tier latency and quota:** local live-model observations saw 8,000 tokens/minute and 100 requests/day on `openai/gpt-oss-20b` response headers; multi-call workflows can wait through 429s, return fewer verified quiz questions than requested, or surface a clear quota error if retries are exhausted.
- **Model configuration:** live trace observed `openai/gpt-oss-20b`; `render.yaml` declares `openai/gpt-oss-120b` with a 20b fallback. The Render environment was not inspected.
- **Fact-checker dependency:** the probe needs a live judge call; on a cold or quota-exhausted instance it shows a clear error rather than faking a rejection.
- **No user-triggered cancellation:** runs have a wall-clock deadline and fail closed, but there is no student-facing cancel endpoint yet.
- **Video availability:** the walkthrough was verified public and playable when checked logged out on 2026-12-26 11:35–11:41 UTC. Visibility can still be changed by the uploader, so recheck logged-out playback immediately before submitting.

---

## Recommended Devpost screenshots

The live walkthrough frames below include the walkthrough’s evidence banner and captions (deployed URL, fresh incognito, build `373a050`, observed model `openai/gpt-oss-20b` in the recording banner). Keep those labels intact. They are all 1440×1000 PNGs. The files were copied byte-for-byte from `/tmp/opencode/live_walkthrough_shots/` to [`docs/evidence/devpost_screenshots/`](evidence/devpost_screenshots/) (SHA-256 matched and dimensions verified); upload these local copies to Devpost.

| Priority | File | Suggested caption |
|---:|---|---|
| 1 | `docs/evidence/devpost_screenshots/03_probe_rejected.png` | **Hero/thumbnail:** The fact-checker rejects a deliberately false claim paired with a real PDF quote. |
| 2 | `docs/evidence/devpost_screenshots/06_ask_source.png` | A verified answer opens the exact source page with the supporting sentence highlighted. |
| 3 | `docs/evidence/devpost_screenshots/07_quiz_question.png` | Quiz questions carry page citations and pass the evidence gate before they are shown. |
| 4 | `docs/evidence/devpost_screenshots/08_grade_plan.png` | A deliberately wrong answer is graded `0 / 6 · GRADE VERIFIED`, with missing points and an updated plan v2. |
| 5 | `docs/evidence/devpost_screenshots/09_plan.png` | The adaptive study plan shows signed minute changes and topic mastery after the quiz. |
| Optional 6 | `docs/evidence/devpost_screenshots/02_demo.png` | The three-pane study desk with the original CS 210 demo course. |
| Optional 7 | `docs/evidence/devpost_screenshots/01_empty.png` | Empty-first start: upload your own PDF or try the demo course. |

The repository also contains `docs/fact-checker-rejection.png` and `docs/plan-change.png` (captured on earlier `main` @ `8a92a46`). Keep them as repo documentation; prefer the live walkthrough frames above for Devpost because they show the current UI labels and the live-build/model evidence.

---

## Source and evidence links

| Resource | Link |
|---|---|
| Live app | https://study-copilot-xd5s.onrender.com/ |
| Repository (MIT) | https://github.com/ZJoker10/study-copilot |
| Walkthrough video (public; verified logged out 2026-12-26) | https://youtu.be/UOUmSUlr9lo |
| README and setup | https://github.com/ZJoker10/study-copilot#readme |
| Architecture and trust pipeline | https://github.com/ZJoker10/study-copilot/blob/main/docs/ARCHITECTURE.md |
| Live E2E report | https://github.com/ZJoker10/study-copilot/blob/main/docs/LIVE_E2E_2026-12-26.md |
| Raw live E2E log | https://github.com/ZJoker10/study-copilot/blob/main/docs/evidence/live_walkthrough_2026-12-26.json |
| Evaluation methodology and 36/36 report | https://github.com/ZJoker10/study-copilot/blob/main/docs/EVALUATION.md |
| Overnight final audit and verification details | https://github.com/ZJoker10/study-copilot/blob/main/docs/OVERNIGHT_FINAL_AUDIT.md |
| CI workflow | https://github.com/ZJoker10/study-copilot/actions |

> **Note on earlier status docs:** repository status documents dated before the 2026-12-26 11:35 UTC YouTube check (including `docs/OVERNIGHT_FINAL_AUDIT.md`, `docs/SUBMISSION_CHECKLIST.md`, and the currently pushed README at `758391c`) describe the walkthrough as local/not uploaded and use an older working tagline. The public-video verification and live-app snapshot at the top of this document supersede those lines; the local README edit is pending entrant commit/push.
