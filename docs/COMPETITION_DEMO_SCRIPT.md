# Study Copilot — Final Competition Demo Script

**Target length:** 2:50–3:20 (within Devpost's 2–4 minute guidance)  
**Format:** 1440×900 or 1920×1080, 100% browser zoom, light theme, bookmarks hidden, notifications off  
**Live app:** <https://study-copilot-xd5s.onrender.com/>  
**Deployment note (2026-12-26):** code through `381c800` is pushed to `origin/competition/zyrelyx` and `origin/main`. Live Render deployment of `381c800` was verified at 2026-12-26 00:22:11 UTC via `/health` reporting `build: 381c800fd2370552d4507a07accc615645ff89fa`, with root 200, new static UI labels, and empty-first `/api/state`. Record only after a fresh incognito live pass on this build confirms the UI/model/network behavior you plan to show. The script describes current `381c800` behavior and labels (`Reset workspace`, trace card, `Cited quotes checked verbatim` summary badge, cached-demo labeling, etc.).

## Before recording

- [ ] Confirm `/health` still reports build `381c800fd2370552d4507a07accc615645ff89fa`, then run one fresh incognito live pass and check the model reported in trace/`model_used` (earlier live observations reported `openai/gpt-oss-20b` while `render.yaml` declares `openai/gpt-oss-120b`). No live-Groq E2E was rerun on `381c800` during the audit, so verify the live LLM path before recording.
- [ ] Wake the Render instance and wait for the first load to finish. Cold starts can take about a minute.
- [ ] Set up a short text-based PDF with clear section headings (1–2 pages) only if you plan to show the optional own-PDF segment. A heading-rich PDF derives topics without extra LLM calls; the upload still makes at most one overview call.
- [ ] Check Groq quota and avoid `QUOTA_EXCEEDED` on camera. Free-tier `openai/gpt-oss-20b` has an 8,000 tokens/minute window; consecutive calls can wait through 429 retries (observed 43–62 s for grade/4-question quiz) and may fail if retries exhaust. Do not fake a failed call. If quota is low, follow the compact path and use cached demo results (the UI will label a cached probe result). A 2-question quiz is the faster, more reliable on-camera choice; a 4-question quiz can return only 2 verified survivors after rejecting/repairing drafts.
- [ ] Do one silent rehearsal, then click **Reset workspace** if you want fresh live generation on camera (Reset clears this process's shared demo cache and returns the workspace to the empty screen). Click **Try the demo course** only when recording starts on the demo, or start on the empty screen to show the empty-first flow.
- [ ] Open DevTools Network/Console once to confirm no errors; close DevTools and any private tabs before recording. Never show `.env`, API keys, terminal output, or other browser tabs.

## Full script (~3:10)

| Time | Action | Spoken line | Expected on screen |
|---|---|---|---|
| 0:00–0:15 | Start on a fresh incognito landing page. Point at the empty-state card and the two actions. | “This is Study Copilot: exam prep that fact-checks itself. It answers from your PDFs, grades practice quizzes, and adapts a study plan — but only after verification. The app starts empty: upload your own PDF, or try the demo course. Nothing auto-loads.” | Empty study desk; **Start empty, with your own PDF or the demo course.** with **Upload your PDF** and **Try the demo course**; one pink primary action. |
| 0:15–0:28 | Click **Try the demo course**. Point at the three panes and the checked summary. | “The demo is CS 210: Algorithms and Data Structures, with four original lecture PDFs. Sources on the left, study chat in the middle, study tools on the right. The course summary says its cited quotes were checked verbatim against the sources, and every citation previews the quote and opens the highlighted page.” | Demo course title, four source cards, checked course summary with badge `Cited quotes checked verbatim`, three suggested questions built from real section headings, tools pane. |
| 0:28–0:48 | In **Study tools → SYSTEM_SCAN.EXE**, read the explanation, then click **Test the fact-checker**. Wait for the result. | “To show rejection honestly, this sends a deliberately false claim with a real quoted sentence from Lecture 4, page 4, through the same verification pipeline as real answers. The deterministic quote check passes because the quote is real; the independent judge catches the contradiction.” | **REJECTED** stamp, verdict `unsupported`, judge issue, citation **[1]**, trace auto-expanded with `check_citation` and `integrity_probe`. |
| 0:48–1:08 | Click citation **[1]** to open the source dialog with the quote highlighted, then close it. Point at **How this was checked** (first card in Study tools) and click **Show full timeline** if collapsed. | “Here is the real quote, highlighted on the page. And in How this was checked, every handoff is recorded: the deterministic quote check, then the judge's rejection. No hidden steps.” | Source modal with `mark.quote-highlight`; trace card status `Checked · …` and full timeline with statuses and latencies. |
| 1:08–1:28 | Click the suggested question **“Why can't Dijkstra's algorithm handle negative edge weights?”** (or another suggestion) and click **Ask my notes**. Wait for the verified answer. | “Now a grounded question from the demo notes. Retrieval searches page-aware chunks with SQLite FTS5, drafts an answer with citations and claims, and the Verifier checks the quotes deterministically before the judge runs.” | Verified answer with numbered citations and **VERIFIED** stamp; trace shows `fts5_search`, `draft_answer`, `verify_answer`, and possibly one `repair_answer`. |
| 1:28–1:38 | Click citation **[1]** in the answer, show the highlighted quote, close it. | “Clicking a citation opens the exact source page with the quoted sentence highlighted. If an answer can't be confirmed after one repair attempt, the answer is withheld — the unverified text is never shown.” | Source page with highlighted quote. |
| 1:38–1:46 | In **Study tools**, point at **How this was checked** cards/status and the claim evidence in the timeline. | “The trace records claim-level and citation checks, attempts, judge calls, and latencies. That evidence is stored with the run in SQLite.” | Trace timeline with structured events and details; status line. |
| 1:46–2:22 | In **Study tools → Quiz**, set **Questions** to **2** and click **Generate quiz**. When the question appears, type a deliberately wrong answer such as **“Any weights work, including negative ones.”** and click **Check my answer**. | “Next, grounded quiz questions with rubrics and citations. I'm answering this wrong on purpose. The grade draft is checked for rubric arithmetic and citations, then judged. This stamp verifies the grading, not whether my answer was right. If the grade is rejected, it is not saved and the plan does not change.” | Question card; score **0 / 2**; **GRADE VERIFIED**; scope note **“This checks the grading, not whether your answer was right.”**; **What was missing**; **Where to read**; **Plan v2 updated: …**; trace shows `grade_answer`, `verify_grade`, `replan`. |
| 2:22–2:38 | Point at the **Study plan** card: version, reason text, signed minute deltas, topic mastery bars, day-by-day timeline. | “Because I missed that topic, the deterministic Planner reallocates the exact 60-minute daily budget: the weak topic gains minutes and the stronger topic gives some up, with a plain-English reason and signed deltas. Every day still sums to 60 minutes.” | New plan version, reason line, signed minute delta(s), mastery bar, day-by-day timeline. |
| 2:38–2:46 | Click **Finish quiz** (or **Next question** then finish) to show the quiz summary. | “At the end, only verified grades are counted, with a per-question review and a retake option.” | Quiz summary with **Verified score**, per-question review rows, **Retake this quiz**. |
| 2:46–2:58 | In **Study guide PDF**, click **Download summary PDF**. Open the downloaded PDF briefly if time allows. | “The study guide PDF is built deterministically from stored verified data: checked quotes, topic-matched excerpts, mastery, the plan, and practice questions with an answer key. No extra model calls.” | PDF download; PDF pages with summary, key points, plan, practice questions. |
| 2:58–3:10 | In **Sources**, point at the upload form and **Reset workspace**, or optionally upload the prepared text PDF (if time permits). Do not wait through a slow upload on camera. | “You can create your own course or upload a text PDF; uploading while the demo is active creates a separate course and leaves the demo untouched. Reset workspace returns to the empty screen, and the demo only returns when you click Try the demo course again. Study Copilot: grounded answers, verified grades, and a plan that explains every change.” | Upload/create forms in Sources; or new user course selected with verified summary/topics; reset returns to the empty start screen. |

## Compact path (~2:40) if upload or latency slows you down

Skip the optional own-PDF upload and the quiz summary. Keep these beats:

1. Empty-first start → **Try the demo course**.
2. **Test the fact-checker** → **REJECTED**, real highlighted quote, trace.
3. Suggested question → **VERIFIED** answer with citation.
4. 2-question quiz → wrong answer → **0 / 2**, **GRADE VERIFIED**, scope note, **What was missing** / **Where to read**, plan v2 with signed delta.
5. **Download summary PDF**.
6. **Reset workspace** returns to empty; close with the tagline.

Do **not** cut the deliberate-false-claim explanation, the **GRADE VERIFIED** scope note, or the plan-change explanation.

## If something goes wrong on camera

- **Render is asleep:** stop recording; wait for the page to load and reset to empty, then restart. Do not narrate over a cold-start error as if it were a result.
- **`QUOTA_EXCEEDED` or provider error:** show the clear error message and the cached demo answer/quiz/probe if available, state honestly that live generation needs model quota, or record later. Never present a cached or synthetic result as a fresh live model call.
- **A natural answer is withheld:** that is a real fail-closed outcome. Show the **I couldn't confirm this from your notes** card with **Pages to read** and **How to rephrase**, and explain that unverified text is never displayed. Do not claim it was repaired.
- **Unexpected UI state or console error:** stop, record again after fixing the environment.

## Post-recording check

- [ ] Video is 2:40–3:25 and every spoken claim matches what is visible.
- [ ] The live URL is visible and the recording is not edited or staged.
- [ ] Say “deliberately false claim” when introducing **Test the fact-checker**.
- [ ] Say that **GRADE VERIFIED** verifies the grading itself, even when the student's answer earned 0 points.
- [ ] No API keys, `.env` contents, terminal output, or private browser tabs appear.
- [ ] Audio/video are in sync; citation dialogs close before moving on.
- [ ] Upload the video as **Public or Unlisted** (not Private), verify playback in a logged-out window, and paste the URL into Devpost and [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md).

## Reference screenshots

- [fact-checker-rejection.png](fact-checker-rejection.png) — live deliberate-false-claim rejection card (captured on `main` @ `8a92a46`; historical).
- [plan-change.png](plan-change.png) — live quiz-driven plan version change with signed minute deltas (captured on `main` @ `8a92a46`; historical).
