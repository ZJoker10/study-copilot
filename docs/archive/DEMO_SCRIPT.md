# Demo Script (~3 minutes)

> **Historical archive — Zyrelyx Global AI Hackathon 2026, not active ForgeHacks December 2026 material.** See [README.md](README.md) in this folder for the active ForgeHacks documentation. Links to removed competition-era docs are not maintained.

> **Historical archive (superseded for the Zyrelyx submission).** This older script predates the empty-first/reset lifecycle and structured traces. Use [COMPETITION_DEMO_SCRIPT.md](COMPETITION_DEMO_SCRIPT.md) for the final timed walkthrough.

For a timed click-by-click rehearsal sheet with spoken lines and expected screen states, see [VIDEO_REHEARSAL.md](VIDEO_REHEARSAL.md) (also archived).

## Setup

1. Open https://study-copilot-xd5s.onrender.com/. The app starts on an **empty screen** with two buttons: **Upload your PDF** and **Try the demo course**. First load can take about a minute on Render's free tier. Click **Try the demo course** to load the **CS 210: Algorithms & Data Structures** demo course with four original lecture PDFs and an exam date 10 days out. (Or click **Test the fact-checker**, which switches to the demo automatically.)
2. Point out the three-pane source notebook: **Sources** on the left (course selector, PDFs, upload, create course, study-guide download), **Study chat** in the middle (verified course summary, three suggested questions, fixed question box at the bottom), and **Study tools** on the right (Study guide PDF, Quiz, Study plan, Test the fact-checker, How this was checked). On mobile these are three tabs.
3. Note the calmer Y2K styling: soft 1px borders, pink only for primary actions, pixel font only in the app name.

## 0. Course summary and citations (~20s)

- At the top of **Study chat**, show the short course summary with "Checked against your sources" and numbered citations `[1]`–`[4]`.
- Hover or tap a citation to preview the quoted sentence; click it to open the source page with the quote highlighted.

## 1. Grounded Ask (~40s)

- Click a suggested question from real section headings — for example **"Explain Asymptotic Analysis in your own words."** — and submit **Ask my notes**.
- Study chat shows the verified answer with numbered citations such as **[1] Lecture 4, p. 4** and a **VERIFIED** stamp.
- Click a citation: the source dialog opens on that page with the verbatim quote highlighted.
- In **How this was checked** (first card in Study tools), point to the live status line, then click **Show full timeline** to show the handoffs (`Orchestrator → Retrieval` search, `Retrieval` draft, `Retrieval → Verifier` check).
- If an answer cannot be confirmed twice, the card says **I couldn't confirm this from your notes** with **Pages to read** and **How to rephrase** — the unverified answer is never shown.

## 2. Quiz and grading (~65s)

- In **Study tools → Quiz**, set **Questions** to **2** and click **Generate quiz**. Unsupported questions are dropped rather than shown.
- Type a wrong answer on purpose (for example **"Any weights work, including negative ones."**) and click **Check my answer**.
- Point out the large **SCORE 0 / 2**, the **GRADE VERIFIED** stamp, and the scope note **"This checks the grading, not whether your answer was right."**
- Show **What was missing** and **Where to read**, then click **Next question** (a rejected grade would not be saved and would show RETRY).
- Finish the quiz to show the end-of-quiz summary: verified total, per-question review, and **Retake this quiz**.
- In **Study plan**, show the new plan version, the plain-English reason, and **What moved after the quiz** with signed minute deltas.
- In **Study guide PDF**, click **Download summary PDF** to show the printable study guide built from verified material.

## 3. Study plan (~25s)

- Show the latest plan version and reason line, topic mastery bars, and the day-by-day timeline.

## 4. Test the fact-checker (~30s)

- In **Study tools → SYSTEM_SCAN.EXE** (or the chat shortcut), say clearly that this uses a **deliberately false claim** paired with a real quoted sentence through the real pipeline (not a staged natural failure).
- Click **Test the fact-checker**. From an empty screen this automatically switches to the demo course first. The chat shortcut switches to Study tools immediately and shows live progress while the run executes.
- Show the **REJECTED** stamp with the judge's issue (`unsupported`): deterministic quote checking passed, so the independent LLM judge caught the contradiction.
- Open the citation to show the quote is real and highlighted; open **How this was checked → Show full timeline** to see `check_citation` and `integrity_probe`.

## 5. Your own PDFs and reset (~20s)

- In **Sources**, create a course (title + optional exam date), or upload a text-based PDF while the demo is active: this starts a separate course and leaves the demo untouched. Uploading from the empty screen also starts a new user course.
- The upload makes at most one LLM call for the checked course summary/topics; the summary is hidden if verification fails, and a deterministic extractive summary is used if the overview call is unavailable. Suggested questions are built from real section headings with no extra LLM calls.
- Invalid uploads show a clear inline error such as "File does not start with %PDF magic bytes."
- Switch courses with the selector. Click **Reset workspace** to return to the empty start screen; your own uploads and courses are cleared, and the demo course is not restored until you explicitly click **Try the demo course** or **Test the fact-checker**.

## Quota and latency note

If the Groq FREE tier quota is exhausted, the app shows a clear `QUOTA_EXCEEDED` message with `Retry-After`, and cached demo answers and quizzes remain available. On the FREE tier the budget is ~12–14 full uncached demo runs/day (10 RPM / 100 RPD / 8K TPM / 200K TPD). Uncached answers can take 20–30 seconds when the free-tier model queue is busy; live progress and elapsed time are shown while waiting.
