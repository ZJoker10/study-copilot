# Demo Script (~3 minutes)

## Setup

1. Open the live URL. The preloaded **CS 210: Algorithms & Data Structures** demo course is restored on startup with four original lecture PDFs and an exam date 10 days out.
2. Point out the three panels: Course & Sources (left), study tabs (center), Agent Trace (right).

## 1. Grounded Ask (~35s)

- Ask: **"What edge weights does Dijkstra's algorithm require?"**
- Center panel shows the grounded answer and a clickable citation `[doc_demo_graphs p.4]`.
- Click the citation: the source-peek modal highlights the exact verbatim sentence from page 4.
- Right panel shows `Retrieval → Quiz → Verifier` handoffs with latencies.

## 2. Quiz and Grading (~70s)

- Open the **Quiz** tab, choose 4 questions, click **Generate quiz**.
- Right panel shows `Retrieval → Quiz (draft) → Verifier (batch)`; any unsupported question is dropped rather than shown.
- Answer the Dijkstra question with **"All edge weights must be non-negative."** and submit.
- Show the grade, rubric points, citation, and the **Plan v2** card with `Why it changed` and the exact minute deltas.

## 3. Plan Tab (~25s)

- Open **Plan** to show the day-by-day schedule, the version history, and the deterministic reason text derived from mastery evidence.

## 4. Verifier Integrity Probe (~30s)

- Open **Verifier probe** and explain the label: this is a deliberately false claim paired with a real quoted sentence, run through the real pipeline (not a staged natural failure).
- Click **Run verifier integrity probe**.
- Show the verdict `unsupported` and the judge's issues; deterministic quote checking passed, so the LLM judge caught the contradiction.

## 5. Upload and Reset (~20s)

- Upload a short text-based PDF (optional if time permits) and show it indexed immediately via FTS5.
- Click **Reset demo** to restore the preloaded course and clear the cache.

## Quota note

If the Groq FREE tier quota is exhausted, the app shows a clear `QUOTA_EXCEEDED` message with `Retry-After` and cached demo answers remain available. On the FREE tier the budget is ~12–14 full uncached demo runs/day (10 RPM / 100 RPD / 8K TPM / 200K TPD).
