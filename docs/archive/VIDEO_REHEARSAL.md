# Study Copilot — 3-Minute Video Rehearsal Checklist

> **Historical archive — Zyrelyx Global AI Hackathon 2026, not active ForgeHacks December 2026 material.** See [README.md](README.md) in this folder for the active ForgeHacks documentation. Links to removed competition-era docs are not maintained.

> **Historical archive (superseded for the Zyrelyx submission).** This rehearsal sheet assumes the demo auto-loads and refers to the removed **Reset demo** label. The current empty-first UI uses **Upload your PDF**, **Try the demo course**, and **Reset workspace**; use [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md) instead.

Target length: **2:50–3:00**. Record at 1440×900, 100% zoom, default light theme, with browser notifications off and the bookmarks bar hidden.

## Before recording (10 minutes before)

- [ ] Open https://study-copilot-xd5s.onrender.com/ and wait for the demo course **CS 210: Algorithms & Data Structures** to load. This also confirms Render is awake (first load can take about a minute).
- [ ] Click **Reset demo** so the demo workspace starts clean.
- [ ] Pre-warm the demo cache and check quota: ask the Dijkstra suggested question once, and generate a **2-question** quiz once. These demo calls are cached in the running instance, so the recorded run is faster and uses fewer Groq requests.
- [ ] Have a short 1–2 page text PDF ready with clear headings (for example a nutrition handout). A heading-based PDF derives topics without an LLM call; the single upload overview call is still made and verified.
- [ ] Do one silent click-through of the steps below, then one timed pass with spoken lines, then record. Do not record the first pass.
- [ ] If the live app shows `QUOTA_EXCEEDED`, stop and record later; do not fake a result. Cached demo Ask and Quiz results can still be shown, but grading and the fact-checker probe need the LLM.

## Timed run sheet

| Time | Click / action | Spoken line | Expected on screen |
|---|---|---|---|
| 0:00–0:12 | Start on the demo desk. Move the pointer over the three panes: **Sources**, **Study chat**, **Study tools**. | “This is Study Copilot: exam prep that fact-checks itself. It answers from your PDFs, grades quizzes, adapts your study plan, and shows every agent handoff.” | Demo course, course summary, three suggested questions, tools on the right. |
| 0:12–0:24 | Hover or tap a numbered citation in the course summary, then click it. Close the source dialog. | “The summary is checked against your sources, and every numbered citation previews the quote and opens the exact highlighted sentence.” | Citation tooltip, then source dialog with `mark.quote-highlight`. |
| 0:24–0:36 | Click the suggested question **“Why can't Dijkstra's algorithm handle negative edge weights?”** and submit **Ask my notes**. | “First, a grounded question from the demo lectures.” | Answer with **VERIFIED** stamp and numbered citations. |
| 0:36–0:48 | Click citation **[1]**; close the dialog. | “The Retrieval agent searches the chunks and drafts an answer; the Verifier checks the quoted evidence before showing it.” | Source page with quote highlighted. |
| 0:48–0:58 | In **How this was checked**, point at the live status line, then click **Show full timeline**. | “On the right, every handoff is timed and visible: search, draft, then Verifier check. No hidden steps.” | Status line (`Checked · N steps…`) and full timeline with latencies. |
| 0:58–1:08 | In **Study tools → Quiz**, set questions to **2** and click **Generate quiz**. | “Next, grounded quiz questions with rubrics and citations.” | Question card with topic, prompt, citation, large answer box, and Next flow. Trace shows `draft_questions` and `verify_questions`. |
| 1:08–1:28 | Type a wrong answer such as **“Any weights work, including negative ones.”** Click **Check my answer**. | “I'm answering this wrong on purpose. The Verifier checks the grade, the rubric arithmetic, and the cited quote before saving it. This stamp checks the grading, not whether my answer was right.” | **SCORE 0 / 2**, **GRADE VERIFIED**, scope note, feedback, **What was missing**, **Where to read**, and **Next question**. Trace shows `grade_answer`, `verify_grade`, and `replan`. |
| 1:28–1:40 | Finish the quiz to show the end-of-quiz summary. Point at the verified total, per-question review, and **Retake this quiz**. | “At the end, only grades confirmed by the fact-checker are counted, and I can review each question or retake the quiz.” | Quiz summary with verified score, review rows, and retake button. |
| 1:40–1:52 | Point at the **Study plan** card: version, reason, **What moved after the quiz**, mastery bar, timeline. | “Because I missed that topic, the Planner reallocated minutes: the weak topic gains time and the stronger topic gives some up. The reason is written in plain English, and mastery is tracked per topic.” | New plan version, signed minute deltas, topic mastery bar, day-by-day timeline. |
| 1:52–2:02 | Click **Download summary PDF** in **Study guide PDF** (or in Sources). | “The study guide PDF is built from verified material: checked quotes, key points, my plan, and practice questions.” | PDF download with verified summary, key points, plan, and practice questions. |
| 2:02–2:12 | Click **Test the fact-checker** in **SYSTEM_SCAN.EXE**. Point at its explanation. | “To show rejection honestly, this sends a deliberately false claim paired with a real quote through the same pipeline. It is not a staged natural failure.” | Explanation text, load note, **Test the fact-checker** button. |
| 2:12–2:26 | Click **Test the fact-checker**. Wait for the result card. Click its citation briefly if time allows. | “The deterministic quote check passes, then the independent judge catches the contradiction and rejects the claim.” | **REJECTED** stamp, `unsupported` verdict, judge issue, citation, and `check_citation` + `integrity_probe` in the trace. |
| 2:26–2:44 | In **Sources**, create a course: title **“Nutrition Basics”**, exam date **2026-12-31**. Click **Create course**. Upload the prepared PDF and wait for it to appear. | “For your own material, create a course and upload a PDF. One checked call builds a short summary and topics, the plan is rebuilt, and suggested questions are generated for that course without extra model calls.” | New course selected, inline feedback, upload-first state before upload, then document card, checked summary, suggested questions, and plan v1 timeline after upload. |
| 2:44–2:50 | Upload an invalid non-PDF file if prepared, or point out the validation message. | “Invalid uploads are rejected clearly, and the demo course is never modified by your files.” | Inline error such as “That file is not a PDF” or “File does not start with %PDF magic bytes.” |
| 2:50–2:56 | Switch the course selector back to **Demo course**. Click **Reset demo**. | “Reset demo restores the CS 210 demo at any time. Your own courses stay in the selector.” | Demo course restored, CS 210 summary and questions visible. |
| 2:56–3:00 | End on the demo Study chat or Study plan view. | “Study Copilot: grounded answers, verified grades, and a plan that explains every change.” | Clean demo desk with the three panes visible. |

## Optional cuts if running long

- Skip the prepared own-PDF upload and just point to the course form, PDF control, and **Reset demo** (saves ~20 seconds).
- Do not skip the deliberate-false-claim explanation or the **REJECTED** result; that is the clearest evidence of the Verifier gate.
- Do not wait for a natural Ask rejection on camera. Use **Test the fact-checker** instead.

## Recording and post-check

- [ ] Recording is between 2:40 and 3:05 and all spoken claims match what is visible.
- [ ] Say “deliberately false claim” when introducing **Test the fact-checker**.
- [ ] Say that **GRADE VERIFIED** verifies the grade itself, even when the student's answer earned 0 points (the scope note is visible on screen).
- [ ] No API keys, `.env` contents, terminal output, or private browser tabs are visible.
- [ ] Check audio sync and that the citation dialog closed before moving on.
- [ ] Confirm the live URL is visible in the recording and that the result was not edited or staged.

## Reference screenshots

- `docs/fact-checker-rejection.png` — live deliberate-false-claim rejection card.
- `docs/plan-change.png` — live quiz-driven plan version change with minute deltas.
