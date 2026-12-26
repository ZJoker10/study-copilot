# ForgeHacks December 2026 — Demo Script & Storyboard

**Purpose:** Script, recording checklist, and metadata for the required public demo video (≤3 minutes). Shows the exact interaction sequence with expected on-screen results so the recording can be done in one take. **Draft only — the video has not been recorded or uploaded.**

**Max length:** 3:00. **Target runtime:** 2:45–2:55.

## Provider Status (2026-12-26)

- **Local live Groq check:** A single local smoke attempt with `LLM_PROVIDER=groq` (using the local environment, no secret values printed) returned a run that failed immediately with `LLM_UNAVAILABLE`. Live Groq is not working from the local environment.
- **Hosted live Groq check:** The existing Render service auto-deployed the pushed release (`build 69b8990`) and a live smoke against it succeeded for a grounded ask (~2.1s, `openai/gpt-oss-20b`, `cached=false`), 2-question quiz generation (~7.4s), the fact-checker rejection probe (~11.1s, `unsupported`), and one verified 5/5 grade (~4.9s). The next grading request failed with `QUOTA_EXCEEDED` after retries (~30s). Hosted live Groq is real but free-tier quota is a genuine mid-demo risk; see [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md).
- **Deterministic demo (recommended for a reliable one-take recording):**
  ```bash
  LLM_PROVIDER=fake DATA_DIR=/tmp/opencode/forgehacks-demo-data \
    env -u PYTHONPATH .venv/bin/python scripts/dev_demo_server.py
  ```
  Open `http://127.0.0.1:8123` (or set `PORT`). This is a **development-only helper** (`scripts/dev_demo_server.py`): it runs the real FastAPI app and UI and replaces only the LLM provider with a deterministic `DemoLLM` that returns grounded responses built from the demo lecture quotes (including a deliberate rejection for the fact-checker probe and for a wrong Dijkstra quiz answer). No API key, no network, no quota variance.

  Note: starting the normal app with `LLM_PROVIDER=fake` and no queue yields an empty fake provider and is **not** suitable for a live demo; use this script or a real provider.
- **If the user wants a live-provider recording:** use the deployed service `https://study-copilot-xd5s.onrender.com/` or a local instance with a working `GROQ_API_KEY` (`LLM_PROVIDER=groq`). First rehearse a full ask/quiz/grade ×2/probe sequence and confirm quota is available. Live free-tier calls can be slower and can return `QUOTA_EXCEEDED` (observed on the second hosted grade during the smoke check), and live quiz questions will differ from the deterministic ones named in scenes 4 and 7 — answer whatever grounded questions appear (one correctly, one deliberately wrong) and do not claim exact wording that is not on screen. If any live call fails during recording, switch to the deterministic demo and disclose it; never edit or fake a result. **Preferred if reliable, but the deterministic server is the safer one-take path for this deadline.**
- **Mandatory disclosure when using the deterministic demo:** state in the narration and put a visible caption/lower-third on screen: **"Demo uses deterministic demo responses — not a live LLM."** Repeat this in the video description. The deterministic 36/36 evaluation is synthetic guardrail verification, not live-model accuracy.

## Pre-Recording Checklist

- [ ] Set up a fresh data directory (delete or use a new `DATA_DIR` path under `/tmp/opencode/`), start `scripts/dev_demo_server.py`, and confirm `curl http://127.0.0.1:8123/healthz` returns `{"status":"ok",...}`.
- [ ] Close other browser tabs/apps; disable notifications and screen savers; hide any terminal containing secrets or `.env`; never show API keys, tokens, or personal data on camera.
- [ ] Browser window at 1440×900, 100% zoom, default theme (dark EMBER/INFERNO), fresh private/incognito window so the workspace starts empty.
- [ ] Have `docs/evidence/forgehacks/forgehacks-thumbnail.png` ready for the video thumbnail.
- [ ] Rehearse once without recording; verify the exact labels/buttons shown below are present in the current UI. The UI may show "Evidence Gate probe" above **Test the fact-checker** in Study tools.
- [ ] Prepare recording software at 1080p/30fps or 1440×900 capture; test microphone levels.
- [ ] Optional: re-run `/usr/bin/python3 scripts/capture_forgehacks_screenshots.py` against a fresh demo server and confirm `console/page errors: []` before recording.

## Video Sequence (target 2:45–2:55; hard cap 3:00)

### Scene 1 — Landing / Product Purpose (0:00–0:15, 15s)

- **Action:** Open the app on a clean workspace.
- **On screen:** EMBER/INFERNO landing: deep charcoal background, `STUDY COPILOT` wordmark, tagline "Evidence-gated exam prep", one molten-orange primary action **Upload your PDF**, secondary **Try the demo course**, and the empty-first explanation.
- **Caption/lower-third (throughout recording, or at minimum here and Scene 8):** "Recorded with deterministic demo responses — not a live LLM."
- **Narration (about 15s):** "Study Copilot turns lecture PDFs into cited answers, verified quizzes and grading, an adaptive study plan, and a printable study guide. Every generated answer, quiz question, and grade must pass an Evidence Gate before it is shown or saved."

### Scene 2 — Open/Upload a Study Document (0:15–0:30, 15s)

- **Action:** Click **Try the demo course**, which opens the demo course with four lecture PDFs. (Alternative: briefly point out **Upload your PDF** in the Sources panel; do not spend time uploading a file unless it is already prepared and its verification completes reliably.)
- **On screen:** CS 210 demo course with four lecture PDFs (Lecture 1: Asymptotics, Lecture 2: Sorting, Lecture 3: Trees, Lecture 4: Graphs), Sources panel with four colored lecture cards, Study chat in the middle, Study tools on the right with "How this was checked" first, plus the course summary badge "Cited quotes checked verbatim".
- **Narration (about 15s):** "Here's the CS 210 demo course with four lecture PDFs. You can upload your own text-based PDF or open this demo course; the summary and topics come from the notes."

### Scene 3 — Grounded Answer + Inspectable Citation (0:30–0:55, 25s)

- **Action:** Ask **"What is the time complexity of merge sort?"**; hover the first citation to show the quote preview, then click it to open the source page with the quote highlighted, then close the modal.
- **On screen:** Grounded answer with a warm-green **VERIFIED** stamp, numbered source chips, claim/citation evidence, and a hover preview showing the verbatim quote. Clicking a citation opens the source passage modal with the quote highlighted in amber (`Lecture 2, p. 2`: "By the Master Theorem this is Theta(n log n) in the best, average, and worst cases.").
- **Narration (about 25s):** "I'll ask for the time complexity of merge sort. The answer is stamped VERIFIED, with numbered citations. Hovering shows the verbatim quote, and clicking opens the source page with that exact sentence highlighted. The deterministic check confirms the quote is on the page; a fresh LLM judge checks it supports the claim."

### Scene 4 — Quiz Generation + Grading One Right, One Wrong (0:55–1:30, 35s)

- **Action (deterministic demo script):** In Study tools, set quiz count to 2 and click **Generate quiz**. Answer question 1 (merge sort) with: "Merge sort runs in Theta(n log n) time in the best, average, and worst cases, because its recurrence T(n) = 2T(n/2) + Theta(n) is solved by the Master Theorem." Submit. Then click next and answer the Dijkstra question **wrong**: "Dijkstra's algorithm works with any edge weights, including negative ones." Submit. Finish the quiz to show the summary.
- **Action (live-provider variant):** the live quiz questions can be on different topics (in the hosted smoke check they covered AVL trees and BFS). Answer the first grounded question correctly and deliberately answer the second wrong; keep the narration about *verified vs rejected* generic rather than naming the deterministic topics.
- **On screen:**
  - Q1: warm-green **GRADE VERIFIED** stamp, score, rubric feedback, and plan update.
  - Q2: coral/red **GRADE NOT VERIFIED** stamp with the explanation that the answer contradicts the notes (in the deterministic demo: Dijkstra requires non-negative weights; Bellman-Ford handles negative weights). The rejected grade is **not saved** and does not change mastery or the plan.
  - Quiz summary counts only verified grades (`1 OF 2 GRADES VERIFIED`) with per-question review badges and a truthful note that unverified/skipped questions are left out.
- **Narration (about 35s):** "Now I'll generate a two-question quiz. The first answer is graded against the rubric, verified, and saved; mastery and the study plan update. For the second question I'll deliberately answer wrong: the grade is stamped GRADE NOT VERIFIED, rejected, and never saved, so it cannot change mastery or the plan. The summary counts only the one verified grade; unverified questions are left out of the verified total."

### Scene 5 — Multi-Agent Verification Trace + Limitations (1:30–1:55, 25s)

- **Action:** Expand / scroll the **How this was checked** timeline.
- **On screen:** Structured trace events with agent handoffs, attempt numbers, verifier checks, bounded repair, and withholding for the rejected answer (and `replan` for the verified one). The trace shows `Quiz → Verifier` rejections, a repair attempt, and a second rejection that leads to withholding.
- **Narration (about 25s):** "Every run leaves a trace: retrieval, drafting, checks, judge verdicts, repairs, and withholding. This rejected grade was repaired once and re-judged, then withheld when it still failed. A limit: deterministic checks prove quotes are verbatim on the page, while semantic support depends on the LLM judge, which can miss claims. It's a guardrail, not a guarantee."

### Scene 6 — Adaptive Study Plan (1:55–2:10, 15s)

- **Action:** Scroll to the **Study plan** section.
- **On screen:** Topic mastery bars, a new plan version with plain-English reasons and signed minute changes after the verified quiz grade, and a day-by-day timeline where each day sums to exactly 60 minutes.
- **Narration (about 15s):** "The verified grade updated topic mastery and created a new plan version with signed minute changes and reasons. Every day's allocation still sums to exactly sixty minutes."

### Scene 7 — Fact-Checker Probe Rejection (2:10–2:28, 18s)

- **Action:** Click **Test the fact-checker** in Study tools.
- **On screen:** A coral/red **REJECTED** stamp on the probe card. The card shows the deliberately false claim ("Dijkstra's algorithm remains correct on graphs with negative edge weights…") paired with a real quoted sentence from Lecture 4, page 4 ("Dijkstra's algorithm requires all edge weights to be non-negative."), and the issue explaining the contradiction. The citation opens the source page with the quote highlighted.
- **Narration (about 18s):** "Now the fact-checker probe: a deliberately false claim paired with a real quote from Lecture four. The quote check passes because the sentence is really on the page, but the independent judge catches the contradiction and rejects the claim."

### Scene 8 — Export + Recap + Disclosure (2:28–2:50, 22s)

- **Action:** Click **Download summary PDF** to show the printable study guide (verified summary, checked quotes, mastery, plan, sources, and practice questions with answer key), then return to the main view for the recap/end card.
- **On screen:** Study-guide PDF download; end card with the EMBER/INFERNO identity/thumbnail and the text "Demo uses deterministic demo responses — not a live LLM."
- **Narration (about 22s):** "Download summary PDF exports the verified summary, checked quotes, mastery, plan, and practice questions. Study Copilot: cited answers, verified quizzes and grading, an adaptive plan, and a printable study guide, with unverified output withheld. This recording uses deterministic demo responses, not a live LLM, so the gate behavior is repeatable."
- **Closing text on screen:** "Study Copilot — Evidence-gated exam prep. ForgeHacks December 2026."

## Timing Budget

| Scene | Time | Duration |
|---|---|---:|
| 1. Landing / purpose | 0:00–0:15 | 15s |
| 2. Open/upload document | 0:15–0:30 | 15s |
| 3. Grounded answer + citation | 0:30–0:55 | 25s |
| 4. Quiz + two grades | 0:55–1:30 | 35s |
| 5. Trace + limitations | 1:30–1:55 | 25s |
| 6. Adaptive plan | 1:55–2:10 | 15s |
| 7. Fact-checker rejection | 2:10–2:28 | 18s |
| 8. Export + recap + disclosure | 2:28–2:50 | 22s |
| **Total** | **0:00–2:50** | **170s** |

## Post-Recording / Upload Checklist (Manual — Not Performed)

- [ ] Verify runtime is ≤3:00 (target under 2:55) and the disclosure caption is visible/audible.
- [ ] Verify no API keys, `.env` contents, terminal tabs, personal notifications, or unrelated data appear in frame.
- [ ] Check audio levels and captions/readability; keep 1080p or higher.
- [ ] Upload to YouTube or Vimeo with **Public** visibility (the rules require a public demo video) and the metadata below.
- [ ] Generate/upload `docs/evidence/forgehacks/forgehacks-thumbnail.png` (`1200×630`) as the video thumbnail.
- [ ] Paste the video URL into the Devpost submission and into `docs/FORGEHACKS_SUBMISSION.md` once uploaded.
- [ ] Do not claim live-model accuracy or organizer approval in the title, description, or video.

## Recommended Video Metadata

**Title:** Study Copilot — Evidence-Gated Exam Prep | ForgeHacks December 2026 (AI + Education)

**Description:**

> Study Copilot turns lecture PDFs into cited answers, verified practice quizzes with rubric-based grading, an adaptive study plan, and a printable study guide. An Evidence Gate combines deterministic checks (verbatim quote-on-page citations, course scope, claim-to-citation mapping, rubric arithmetic) with a fresh-context LLM judge and bounded repair; unsupported output is withheld and rejected grades are never saved. Every decision is recorded in a structured trace.
>
> Note: this demo recording uses the repository's deterministic development demo server (grounded demo responses, not a live LLM) so the verification flow is repeatable. The 36/36 evaluation is a synthetic guardrail suite, not a live-model accuracy benchmark.
>
> Track: AI + Education — ForgeHacks December 2026.
> Source code and disclosure: https://github.com/ZJoker10/study-copilot
>
> Chapters:
> 00:00 Overview and purpose
> 00:15 Opening a study document
> 00:30 Grounded answer and source citation
> 00:55 Quiz generation and verified/rejected grading
> 01:30 Multi-agent verification trace and limitations
> 01:55 Adaptive study plan
> 02:10 Fact-checker rejection probe
> 02:28 Study guide export and recap

**Tags (optional):** ForgeHacks, AI Education, study assistant, RAG, evidence verification, source citations, evidence gate, student tools.

## Screenshot Evidence

All files below are **real UI renders** captured with headless Chromium (Playwright) from the app served by `scripts/dev_demo_server.py` — not mockups. They were recaptured on 2026-12-26 after the final UI label fix (`SYSTEM_SCAN.EXE` → **Evidence Gate probe**), with `console/page errors: []`. They live in `docs/evidence/forgehacks/`:

| File | Shows |
|---|---|
| `landing-screenshot.png` | Empty landing / EMBER-INFERNO identity |
| `workspace-screenshot.png` | Demo course loaded (Sources, chat, Study tools) |
| `answer-citation.png` | Verified answer with citation preview |
| `citation-highlight-modal.png` | Source passage modal with verbatim quote highlighted |
| `evidence-gate-rejection.png` | Fact-checker probe **REJECTED** and Evidence Gate probe card |
| `quiz-grade-verified.png` | Quiz question 1 **GRADE VERIFIED** |
| `quiz-grade-rejected.png` | Quiz question 2 **GRADE NOT VERIFIED** (not saved) |
| `quiz-summary.png` | Quiz summary counting only verified grades |
| `verification-trace.png` | Structured verification trace timeline |
| `study-plan.png` | Adaptive study plan with mastery + timeline |
| `mobile-landing.png` | Mobile landing at 390×844 |
| `forgehacks-identity.svg` | Identity source artwork (wordmark, emblem, verification chips) |
| `forgehacks-thumbnail.png` | 1200×630 rendered thumbnail for Devpost/video |

## Technical Notes

- **No live API dependency for recording:** the dev demo server returns deterministic grounded/rejected responses for the demo workflows. This keeps the recording repeatable; it is a dev-only tool and does not change production code paths or the production provider.
- **Honest labeling:** the deterministic demo server is not a live LLM. Do not describe it as a live-model accuracy result; the synthetic 36/36 evaluation and Fake-provider tests are guardrail checks, not live-model accuracy.
- **Branding:** no Zyrelyx branding appears in ForgeHacks-facing material; old Zyrelyx-era docs/evidence are archived under `docs/archive/` and `docs/evidence/archive/`. The EMBER/INFERNO identity is used consistently.
- **Video requirement:** the public video (YouTube/Vimeo, ≤3 min) is a manual action still to be recorded by the user; this repository does not contain the video file.
