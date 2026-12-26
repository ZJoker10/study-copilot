# Study Copilot — Evaluation

> Current code status (2026-12-26): the authoritative final audit is [OVERNIGHT_FINAL_AUDIT.md](OVERNIGHT_FINAL_AUDIT.md), covering pushed code commit `381c800` (98 pytest tests, Ruff clean, JS syntax clean, same 36/36 byte-identical synthetic evaluation). Render deployment of `381c800` was verified via `/health` at 2026-12-26 00:22 UTC and read-only checks; deployed build `373a050` (app/test code identical to `381c800`) passed a fresh incognito live-LLM E2E at 00:36–00:38 UTC with observed live model `openai/gpt-oss-20b` and zero browser/network errors ([LIVE_E2E_2026-12-26.md](LIVE_E2E_2026-12-26.md)). The live-model notes below remain historical local observations on earlier commits/`49da1d5` and are separate from this synthetic guardrail evaluation.

This document describes the offline evaluation suite in `tests/evaluation/` and
what its results do and do not show.

## Integrity statement

All numbers below are **deterministic, synthetic checks** produced by
`FakeLLMProvider` (a queued fake LLM used by the test suite) against the bundled
CS 210 demo course. They measure whether Study Copilot's **guardrails and
workflow invariants** behave as specified:

- unsupported answers are withheld,
- tampered, wrong-page, empty, and cross-course citations are rejected,
- the bounded repair policy recovers when possible and withholds after the limit (answers/grades: one repair; quiz: one repair per deterministically rejected draft),
- bad quiz drafts are filtered, each rejected draft is repaired once, or the quiz is withheld,
- invalid grades are rejected without changing the plan or mastery,
- every planner day sums to exactly 60 minutes,

They are **not** accuracy, latency, or benchmark measurements of live Groq or
Gemini model output. No live model was called to produce these results, and no
result here should be presented as a live-model benchmark or as evidence of
statistical generalization.

## Reproduce

From the repository root:

```bash
env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation
env -u PYTHONPATH .venv/bin/python -m tests.evaluation.run_evaluation \
    --json-out tests/evaluation/latest_report.json \
    --markdown-out tests/evaluation/latest_report.md
env -u PYTHONPATH .venv/bin/python -m pytest tests/evaluation -q
```

`tests/evaluation/test_evaluation_suite.py` verifies that:

1. the suite passes all deterministic checks,
2. two independent runs produce byte-identical JSON, and
3. the committed `latest_report.json` and `latest_report.md` match a fresh run.

The generated report files are committed so reviewers can inspect the full
per-check details without running anything:

- `tests/evaluation/latest_report.json` — machine-readable results
- `tests/evaluation/latest_report.md` — human-readable results with every check

## Results (offline, synthetic)

Suite: `study-copilot-deterministic-evaluation` (schema v1)  
Provider: `FakeLLMProvider (offline synthetic; not live-model accuracy)`  
Outcome: **36 / 36 deterministic checks passed across 8 scenarios (100.0%)**

| Scenario | What is exercised | Checks | Key measured outcome |
|---|---|---:|---|
| `unsupported_answer_withholding` | Fabricated quote rejected deterministically; model-declared unanswerable question | 4/4 | Fabricated answers withheld 1/1; judge called 0 times on deterministic reject |
| `citation_tamper_rejection` | Verbatim quote accepted; tampered, wrong-page, empty, and cross-course citations rejected | 5/5 | Tampered citations rejected 2/2; valid accepted 1/1; cross-course rejected 1/1 without leaking document ID |
| `repair_recovery_and_limit` | Rejected answer repaired once and re-verified; second rejection withheld | 4/4 | Recovery 1/1; repair limit enforced 1/1; attempts recorded as `1 → 2` |
| `quiz_rejection` | Bad draft rejected and repaired once while good quiz succeeds; quiz below minimum withheld | 4/4 | Bad drafts rejected 1/1; per-draft repairs traced (`quiz_draft`, `quiz_repair`, `quiz_repair`); below-minimum quizzes withheld 1/1 (`QUIET_VERIFIER`) |
| `grade_traceability` | Bad rubric arithmetic; judge rejection after one repair; verified grade saved and replanned | 5/5 | Invalid arithmetic grades rejected 1/1; rejected grades without plan change 1/1 (2 tested) |
| `planner_budget_invariants` | 1, 2, 5, 10, 14 topics; weakness weights; exam-date clamps | 8/8 | Every schedule day sums to exactly 60 minutes; 6/6 budget configurations and 2/2 clamp cases pass |
| `workspace_isolation` | Second workspace cannot read state, source page, or run from first workspace | 3/3 | 3/3 isolation checks pass |
| `demo_cache` | Repeated identical demo ask is served from cache | 3/3 | First ask: 2 model calls; cached ask: 0 additional calls and 0 new runs |

Full per-check evidence is in `tests/evaluation/latest_report.md` and
`tests/evaluation/latest_report.json`.

## How the scenarios work

`tests/evaluation/scenarios.py` runs each scenario in an isolated temporary data
directory against the real `Service`, SQLite schema, planner, verifier, and
workflow code paths. Only the LLM is replaced, with `FakeLLMProvider` returning
pre-queued structured Pydantic objects. No network calls are made, and no
application code is bypassed for the measured workflows.

The report intentionally omits timestamps, random run IDs, and temporary paths
so repeated runs are byte-identical for the same commit. Timings are not
reported because fake-provider timings are not meaningful.

## Relationship to the automated test suite

The evaluation suite is a separate, readable summary layer on top of the normal
automated tests (`tests/test_*.py`, 92 tests as of 2026-12-26), which cover the
same invariants plus API, UI-copy, upload, provider fallback and output-budget
classification, per-draft quiz repair, migration, and security edge cases. The
evaluation runner and its pytest wrapper are included in the normal `pytest`
run.

## What is not measured here

- **Live model accuracy or factuality.** Real Groq/Gemini drafts, judges, and
  repairs are not exercised. A live model can still produce unsupported output;
  the system's response is designed to withhold or reject it, and the
  deterministic scenarios verify that gate logic.
- **Latency, throughput, or cost.** Fake-provider calls are near-instant and
  make no network requests. See `README.md` for observed free-tier caveats and
  the demo script for warm-run guidance.
- **Statistical generalization.** The scenarios are hand-constructed regression
  cases, not a sampled benchmark over real courses or model outputs.
- **Grading correctness.** The suite verifies rubric arithmetic, citation
  shape, judge-rejection handling, and fail-closed plan behavior. It does not
  prove that an LLM judge's semantic grading matches a human instructor.

## Live notes (not part of the deterministic suite)

Earlier manual demo runs on deployed `main` @ `8a92a46` (Dec 24–25, 2026)
exercised the fact-checker rejection and an upload → ask → quiz → grade → probe
flow on a non-CS PDF. Those are qualitative smoke observations, not measured
benchmark results, and are not reproduced by the offline runner.

Additional small-sample observations, kept separate from the 36/36 synthetic
result:

- **Live `a7adb01` probe/ask (Dec 25–26, 2026):** fresh workspace reported
  `primary_model: openai/gpt-oss-20b`, `fallback_used: false`; probe verdict
  `unsupported`, ask answerable/verified.
- **Local real-Groq checks on `49da1d5` (`openai/gpt-oss-20b`, Dec 26, 2026):**
  quiz `count=2` succeeded in 3.2 s with 2 verified questions; quiz `count=4`
  succeeded in 61.9 s with 2 verified survivors out of 4 (two deterministically
  rejected drafts each repaired once; one repaired draft judge-rejected, one
  accepted) after multiple 429 waits; quiz → grade `"I don't know."` → plan
  succeeded in ~43 s (attempt-1 missing-citation rejection, repair, judge
  support, saved `0/7`, plan v2); probe + ask succeeded in 4.46 s with one 429.
  Free-tier headers reported 8,000 tokens/minute and 100 requests/day; 429
  retry waits up to 19 s and possible `QUOTA_EXCEEDED` remain live risks.

These live notes report model, date, small sample sizes, and raw outcome
summaries only. They are not an accuracy benchmark, and any future live
evaluation should report its full prompt set, scoring rubric, and raw outputs
alongside the offline deterministic results rather than mixing the two.
