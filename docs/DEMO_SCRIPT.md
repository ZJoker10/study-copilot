# Demo Script (~3 minutes)

## Setup

1. Open the live URL. The preloaded **CS 210: Algorithms & Data Structures** demo course is restored on startup with four original lecture PDFs and an exam date 10 days out.
2. Point out the three panels: Course & Sources (left, with the course selector), study tabs (center), Agent Trace (right).

## 1. Grounded Ask (~35s)

- Ask: **"Why can't Dijkstra's algorithm handle negative edge weights?"** (or click the example chip).
- Center panel shows the grounded answer with clickable, human-readable citations such as **Lecture 4, p. 4**.
- Click a citation: the source-peek modal shows the exact verbatim sentence from that page.
- Right panel shows `Orchestrator → Retrieval` (`fts5_search`), `Retrieval → Retrieval` (`draft_answer`), and `Retrieval → Verifier` (`verify_answer`). If the first quote is not verbatim, the trace shows `rejected` → `repair_answer` → `supported`, as in the README screenshot.

## 2. Quiz and Grading (~70s)

- Open the **Quiz** tab, choose 4 questions, click **Generate quiz**.
- Right panel shows `Retrieval` (`fts5_search`) → `Quiz` (`draft_questions`) → `Verifier` (`verify_questions`); unsupported questions are dropped rather than shown.
- Answer a question, for example with **"All edge weights must be non-negative."** on the Dijkstra question, and submit.
- Show the verified grade, rubric points, citations, and the **Plan v2** card with `What moved after the quiz:` and the exact minute deltas.

## 3. Plan Tab (~25s)

- Open **Plan** to show the latest plan version and summary, the plain-English "why it changed" reason and minute changes, topic mastery bars, and the day-by-day timeline.

## 4. Test the Fact-Checker (~30s)

- Open **Test the fact-checker** and explain the label: this is a deliberately false claim paired with a real quoted sentence, run through the real pipeline (not a staged natural failure).
- Click **Test the fact-checker**.
- Show the `REJECTED` verdict (`unsupported`) and the judge's issues; deterministic quote checking passed, so the LLM judge caught the contradiction.

## 5. Your Own PDFs and Reset (~20s)

- Create a course in the left panel (title + optional exam date), or upload a short text-based PDF while the demo is active: this starts a separate course and leaves the demo untouched.
- Topics are derived from PDF headings, or with one validated LLM topic call per upload when no headings are found. The plan is rebuilt after the upload, and a course with no PDFs shows an upload-first state with Ask/Quiz disabled.
- Use the course selector to switch back to the demo or between your own courses.
- Click **Reset demo** to restore the preloaded demo course, switch back to it, and clear the demo result cache. Your own courses stay in the selector.

## Quota note

If the Groq FREE tier quota is exhausted, the app shows a clear `QUOTA_EXCEEDED` message with `Retry-After` and cached demo answers and quizzes remain available. On the FREE tier the budget is ~12–14 full uncached demo runs/day (10 RPM / 100 RPD / 8K TPM / 200K TPD).
