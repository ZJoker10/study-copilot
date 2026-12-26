# ForgeHacks December 2026 — Proposed Eligibility Disclosure (DRAFT)

**Status:** Draft only — **not posted**. Prepared for the user to review and post manually in the ForgeHacks Devpost Discussions tab before submitting. Nothing in this file has been published, and no organizer approval is claimed or implied.

**Rules reviewed:** [ForgeHacks December 2026 rules](https://forgehacks-december-2026.devpost.com/rules) and [overview/FAQ](https://forgehacks-december-2026.devpost.com/), accessed 2026-12-26.

## Relevant Official Rule Text

- **Rules — Project and Submission Requirements:** "Projects must be substantially created during the hackathon period. Pre-existing projects are not eligible unless the submission clearly states what was added during the event."
- **Rules — resubmission clause:** "Projects submitted to ForgeHacks Online 2026 (October) may not be resubmitted unless the submission clearly describes significant new work done during this event."
- **Overview FAQ:** "Your project must be mainly built during the hackathon. If you build on something that already exists, clearly explain what you added during the event."
- **Rules — questions:** "If you have questions about how these rules apply to your project, post in the Discussions tab so all participants benefit from the same answer."

**Interpretation:** The rules require disclosure of what was added during the event, but disclosure does not by itself guarantee eligibility. This project originated before this ForgeHacks adaptation (built for Zyrelyx Global AI Hackathon 2026, commits 2026-12-24 through 2026-12-26), so the safe path is to ask the organizers directly and keep the disclosure in the submission. **Do not claim eligibility or organizer approval until an organizer explicitly confirms it.**

## Proposed Devpost Discussions Post (Copy/Paste Draft)

**Title:** Eligibility check: adapting a project previously built for Zyrelyx (Study Copilot, AI + Education)

**Body:**

> Hi ForgeHacks organizers,
>
> I'd like to check eligibility before submitting Study Copilot under the **AI + Education** track. I built the underlying project for **Zyrelyx Global AI Hackathon 2026** (commits dated Dec 24–26, 2026). I want to be transparent about what already existed and what I added during the ForgeHacks December 2026 adaptation.
>
> **What already existed before my ForgeHacks adaptation (repository commit `37d75f4`):**
> - FastAPI backend, SQLite (WAL + FTS5) schema, workspace-cookie isolation, PDF upload/text-extraction pipeline.
> - Multi-agent workflow (retrieval, quiz, verifier, planner, orchestrator), the Evidence Gate (deterministic quote/scope/rubric checks, fresh-context LLM judge, bounded repair, fail-closed withholding), rubric-based grading with idempotency and atomic persistence, adaptive study-plan allocation, study-guide PDF export, and the three-pane web UI.
> - 98-test pytest suite, 36/36 deterministic synthetic evaluation suite, and a working Y2K/pixel-themed UI.
>
> **What I added for ForgeHacks (after `37d75f4`):**
> - EMBER/INFERNO visual identity redesign: new palette/surfaces/states in `app/static/app.css` and `app/templates/index.html`, `app/static/favicon.svg`, a malformed closing-tag fix, and updated UI theme tests; the old `SYSTEM_SCAN.EXE` label was replaced with "Evidence Gate probe".
> - Three new regression tests (98 → 101 passing) and matching hardening fixes: malformed/non-object JSON now returns 400 `BAD_JSON` on every JSON endpoint; question/answer limits, upload cap, client-IP proxy trust, and cookie-secure detection read the active settings; the Gemini API key is sent in the `x-goog-api-key` header instead of the URL.
> - ForgeHacks documentation (rules/eligibility, baseline, submission, checklist, test report, demo script, security audit, readiness report), archival and historical labeling of Zyrelyx-era docs/evidence, and README/architecture/evaluation updates.
> - Identity artwork (SVG + 1200×630 thumbnail), a development-only deterministic demo server for repeatable recording/screenshots, a Chromium capture script, and 11 real UI screenshots.
> - AI coding assistants were used to help with implementation, review, documentation, and screenshot capture; the rules permit AI coding tools.
>
> **What did not change:** core retrieval/verifier/planner/LLM algorithms, the database schema, and the evaluation scenarios. The 36/36 deterministic evaluation is synthetic guardrail checks with a fake provider, not live-model accuracy; no live-model benchmark is claimed.
>
> **My question:** Given the rules say pre-existing projects are "not eligible unless the submission clearly states what was added during the event," is Study Copilot eligible for ForgeHacks December 2026 if I clearly disclose the Zyrelyx foundation and the ForgeHacks additions above, or does the pre-existing foundation make it ineligible? If any additional scope of new work is required, could you clarify what would count?
>
> Thank you! I won't submit until I understand how the rules apply and will include this disclosure in the submission either way.

## Short Version for the Devpost "What was added during the hackathon" Field

> Study Copilot has a pre-existing foundation built for Zyrelyx Global AI Hackathon 2026 (commits Dec 24–26, 2026; baseline commit `37d75f4`), including the FastAPI backend, SQLite/FTS5 storage, PDF ingestion, multi-agent Evidence Gate workflow, 98-test suite, 36/36 synthetic evaluation, and the original UI. For ForgeHacks December 2026 I added: the EMBER/INFERNO visual redesign (CSS, template, favicon, UI tests, probe-label fix); three hardening fixes with regression tests (malformed JSON → 400, active-settings limits/proxy/cookie/upload checks, Gemini API key moved to a header; 101 tests total); ForgeHacks documentation and eligibility disclosure; archival/labeling of Zyrelyx-era materials; identity artwork; a dev-only deterministic demo server and Chromium capture script; and 11 real UI screenshots. Core workflow algorithms, database schema, and evaluation scenarios were unchanged.

## Manual Action Checklist (Not Performed)

- [ ] Review and post the draft above in the ForgeHacks Devpost Discussions tab.
- [ ] Wait for an organizer response if asking the eligibility question; do not claim approval unless explicitly confirmed in writing.
- [ ] Include the short disclosure in the Devpost submission's written description regardless of the response.
- [ ] If organizers say the project is not eligible, do not submit it; decide on an eligible alternative.

## Suggested Discussion Link/Reference

- ForgeHacks December 2026 Discussions: https://forgehacks-december-2026.devpost.com/forum_topics
