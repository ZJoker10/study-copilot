# Study Copilot — 3-Minute Video Rehearsal Checklist

Target length: **2:50–3:00**. Record at 1440×900, 100% zoom, default light theme, with browser notifications off and the bookmarks bar hidden.

## Before recording (10 minutes before)

- [ ] Open https://study-copilot-xd5s.onrender.com/ and wait for the demo course **CS 210: Algorithms & Data Structures** to load. This also confirms Render is awake.
- [ ] Click **Reset demo** so the demo workspace starts clean.
- [ ] Pre-warm the demo cache and check quota: ask the Dijkstra example once, and generate a **2-question** quiz once. These demo calls are cached in the running instance, so the recorded run is faster and uses fewer Groq requests.
- [ ] Have a short 1–2 page text PDF ready with clear headings (for example, a nutrition handout). A heading-based PDF derives topics without an LLM call.
- [ ] Do one silent click-through of the steps below, then one timed pass with spoken lines, then record. Do not record the first pass.
- [ ] If the live app shows `QUOTA_EXCEEDED`, stop and record later; do not fake a result. Cached demo Ask and Quiz results can still be shown, but grading and the fact-checker probe need the LLM.

## Timed run sheet

| Time | Click / action | Spoken line | Expected on screen |
|---|---|---|---|
| 0:00–0:12 | Start on the demo desk. Move the pointer over `SOURCES.EXE`, `WORKSPACE.EXE`, and `AGENT_TRACE.EXE`. | “This is Study Copilot. It answers from your PDFs, grades quizzes, adapts your study plan, and shows every agent handoff.” | Demo course, three Y2K windows, three CS 210 example chips. |
| 0:12–0:20 | Click the **Ask** tab. Click the example chip: **“Why can't Dijkstra's algorithm handle negative edge weights?”** | “First, a grounded question from the demo lectures.” | Question fills the Ask input. |
| 0:20–0:32 | Click **Ask**. Wait for the answer card. | “The Retrieval agent searches the lecture chunks, drafts an answer, and the Verifier checks the quoted evidence before showing it.” | **VERIFIED** stamp, answer, and a citation such as **Lecture 4, p. 4**. |
| 0:32–0:42 | Click the citation. Show the `SOURCE_PEEK.EXE` dialog, then close it. | “The citation opens the exact verbatim sentence from that page.” | Source-peek dialog with the quoted lecture text. |
| 0:42–0:52 | Point at `AGENT_TRACE.EXE`; expand one trace detail if useful. | “On the right, every handoff is timed and visible: search, draft, then Verifier check. No hidden steps.” | `Orchestrator → Retrieval` (`fts5_search`), `Retrieval` (`draft_answer`), `Retrieval → Verifier` (`verify_answer`). |
| 0:52–1:02 | Click the **Quiz** tab. Set questions to **2** and click **Generate quiz**. | “Next, grounded quiz questions with rubrics and citations.” | `QUESTION_01.EXE`, topic heading, prompt, citation, answer box. Trace shows `draft_questions` and `verify_questions`. |
| 1:02–1:20 | In the first question's answer box, type a wrong answer. Use **“I don't know.”** or, if the question is about Dijkstra, **“Any weights work, including negative ones.”** Click **Check my answer**. | “I'm answering this one wrong on purpose. The Verifier checks the grade, the rubric arithmetic, and the cited quote before saving it.” | `PASS` stamp (this means the **grade** is verified), points such as **0/2**, feedback, and a `Plan v2` reason line. Trace shows `grade_answer`, `verify_grade`, and `replan`. |
| 1:20–1:38 | Click the **Plan** tab. Wait for **Plan v2** to appear. Point at the reason, minute deltas, mastery bar, and first timeline day. | “Because I missed that topic, the Planner reallocated minutes: the weak topic gains time and the stronger topic gives some up. The reason is written in plain English, and mastery is tracked per topic.” | **Plan v2**, `What moved after the quiz:`, signed minute deltas, mastery bar, day-by-day timeline. |
| 1:38–1:50 | Click **Test the fact-checker**. Point at `SYSTEM_SCAN.EXE` and its explanation. | “To show rejection honestly, this tab sends a deliberately false claim paired with a real quote through the same pipeline. It is not a staged natural failure.” | Explanation text and **Test the fact-checker** button. |
| 1:50–2:08 | Click **Test the fact-checker**. Wait for the result card. Click its citation briefly if time allows. | “The deterministic quote check passes, then the independent judge catches the contradiction and rejects the claim.” | **REJECTED** stamp, `unsupported`, judge issues, citation, and `integrity_probe` in the trace. |
| 2:08–2:32 | In `SOURCES.EXE`, create a course: title **“Nutrition Basics”**, exam date **2026-12-31**. Click **Create course**. Upload the prepared PDF and wait for it to appear. | “For your own material, create a course and upload a PDF. Topics come from the PDF headings, a plan is built, and the example chips are generated for that course without extra model calls.” | New course selected, upload-first state before upload, then document card, example chips, and `PLAN V1` timeline after upload. |
| 2:32–2:42 | Upload a non-PDF or other invalid file if it is prepared, or point out the validation message. | “Invalid uploads are rejected clearly, and the demo course is never modified by your files.” | Error notice such as “File does not start with %PDF magic bytes.” |
| 2:42–2:52 | Switch the course selector back to **Demo course**. Click **Reset demo**. | “Reset demo restores the CS 210 demo at any time. Your own courses stay in the selector.” | Demo course restored, CS 210 examples visible. |
| 2:52–3:00 | End on the demo Ask or Plan view. | “Study Copilot: grounded answers, verified grades, and a plan that explains every change.” | Clean demo desk with the three windows visible. |

## Optional cuts if running long

- Skip the prepared own-PDF upload and just point to the course form, PDF control, and **Reset demo** (saves ~20 seconds).
- Do not skip the deliberate-false-claim explanation or the **REJECTED** result; that is the clearest evidence of the Verifier gate.
- Do not wait for a natural Ask rejection on camera. Use **Test the fact-checker** instead.

## Recording and post-check

- [ ] Recording is between 2:40 and 3:05 and all spoken claims match what is visible.
- [ ] Say “deliberately false claim” when introducing **Test the fact-checker**.
- [ ] Say that **PASS** verifies the grade itself, even when the student's answer earned 0 points.
- [ ] No API keys, `.env` contents, terminal output, or private browser tabs are visible.
- [ ] Check audio sync and that the citation dialog closed before moving on.
- [ ] Confirm the live URL is visible in the recording and that the result was not edited or staged.
