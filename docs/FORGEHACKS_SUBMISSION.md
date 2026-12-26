# ForgeHacks December 2026 — Submission Preparation

## Project Overview

**Title:** Study Copilot — Evidence-Gated AI Study Assistant  
**Track:** AI + Education  
**Tagline:** Evidence-gated exam prep  
**Event:** ForgeHacks December 2026 (deadline Dec 27, 2026, 12:00 PM ET)

**Short Description:** Study Copilot turns lecture PDFs into cited answers, verified practice quizzes with rubric-based grading, an adaptive study plan with exact daily minute allocations, and a printable study guide. Every piece of generated content passes through an evidence gate: deterministic checks (verbatim quote-on-page citation verification, course scope, claim-to-citation mapping, rubric arithmetic) run first, and a fresh-context LLM judge runs only after they pass. Unsupported output is withheld or dropped, rejected grades are never saved, and every decision is recorded in structured trace events.

**What was built during this ForgeHacks adaptation session (2026-12-26):** EMBER/INFERNO visual redesign (`app/static/app.css`, `app/templates/index.html`, `app/static/favicon.svg`), updated UI truthfulness/theme tests, three security-hardening regression tests and fixes (malformed JSON → 400, active-settings limits, Gemini API key in header), ForgeHacks documentation and eligibility disclosure, archival of Zyrelyx-era docs/evidence, identity artwork, 11 real UI screenshots, and a deterministic local demo/capture flow (`scripts/dev_demo_server.py`, `scripts/capture_forgehacks_screenshots.py`).

## Eligibility Disclosure

This project has a pre-existing foundation built for **Zyrelyx Global AI Hackathon 2026** (commits dated 2026-12-24 through 2026-12-26; repository HEAD at baseline `37d75f4`). The core code, database schema, FastAPI backend, PDF extraction pipeline, agent framework, Evidence Gate, synthetic evaluation suite (36/36 checks), 98-test pytest suite, and UI were originally developed for that earlier hackathon.

During the ForgeHacks December 2026 adaptation session the following new work was added (currently in the uncommitted working tree on top of `37d75f4`):

- **EMBER / INFERNO visual identity redesign** — deep charcoal/near-black backgrounds, molten orange (`#ff6b35`), bright amber, hot coral, restrained red, warm off-white text, muted warm-grey secondary text; verification states use warm green (verified), coral/red (rejected), pending amber, and neutral grey, always with a text label/icon in addition to color.
- **Favicon and identity artwork** — `app/static/favicon.svg`, `docs/evidence/forgehacks/forgehacks-identity.svg`, `docs/evidence/forgehacks/forgehacks-thumbnail.png`.
- **UI test updates and three new regression tests** — 98 → 101 passing tests (malformed/non-object JSON 400 handling; active-settings question/answer limits, with the same helper used for upload/proxy/cookie checks; Gemini API key sent via `x-goog-api-key` header).
- **Small hardening fixes** — `app/main.py` `_json_body` validation, active-settings lookups, `app/llm/gemini.py` key header.
- **ForgeHacks-specific documentation** — `FORGEHACKS_RULES_AND_ELIGIBILITY.md`, `FORGEHACKS_BASELINE.md`, `FORGEHACKS_SUBMISSION.md`, `FORGEHACKS_FINAL_CHECKLIST.md`, `FORGEHACKS_TEST_REPORT.md`, `FORGEHACKS_DEMO_SCRIPT.md`, `FORGEHACKS_SECURITY_AUDIT.md`, `FORGEHACKS_READINESS_REPORT.md`; README/ARCHITECTURE/EVALUATION updates.
- **Archival of Zyrelyx-era docs and evidence** — moved to `docs/archive/` and `docs/evidence/archive/` with historical labels; not active ForgeHacks material.
- **Real screenshot capture** — deterministic dev-only demo server + Playwright capture script, producing 11 real UI screenshots in `docs/evidence/forgehacks/` with zero console/page errors.

**Not rewritten in this session:** core retrieval/verifier/planner/LLM behavior and database schema. The pre-existing 36/36 deterministic evaluation and 98 baseline tests were re-run and still pass (101 total with the new tests).

> **Eligibility risk:** the pre-existing foundation was built for a different hackathon. ForgeHacks rules require clear disclosure of what was added during the event. This is flagged as a manual confirmation item — the user should post in the Devpost Discussions tab for the event to confirm eligibility, as the rules suggest questions about applicability be discussed there. We do not claim organizer approval.

## Submission Requirements Checklist

| Requirement | Status | Notes |
|---|---|---|
| **Title** | ✅ Ready | Study Copilot — Evidence-Gated AI Study Assistant |
| **Short description** | ✅ Ready | Paragraph above; adapt for the Devpost field |
| **Track selection** | ✅ Ready | AI + Education |
| **Public demo video (≤3 min)** | ⚠️ Manual action | Not recorded. Script/storyboard in `docs/FORGEHACKS_DEMO_SCRIPT.md`. Upload to YouTube/Vimeo and add the link on Devpost. Incomplete without it. |
| **GitHub repo with updated code** | ⚠️ Manual action | Remote is `https://github.com/ZJoker10/study-copilot`; the ForgeHacks changes are currently **uncommitted/unpushed** on `main` at HEAD `37d75f4`. The user must review, commit, and push normally (no force-push, rebase, or history rewrite) so the public repo reflects the new work. |
| **Written description** | ✅ Ready | Covers problem/target users, technical approach + AI use, real-world impact, and what was added during the event (above) |
| **Screenshots / identity assets** | ✅ Ready | 11 real screenshots + identity SVG + 1200×630 thumbnail in `docs/evidence/forgehacks/` |
| **Architecture diagram** | ✅ Ready | Mermaid diagrams in `README.md` and `docs/ARCHITECTURE.md` |
| **ForgeHacks docs** | ✅ Ready | 8 `docs/FORGEHACKS_*.md` files plus `docs/archive/README.md` |
| **Devpost Discussions eligibility post** | ⚠️ Manual action | User should post disclosure; do not claim approval |

## Repository State

- **Git:** branch `main`, HEAD `37d75f4` ("docs: polish README for hackathon judges"), tags `backup-before-final` and `v1.0-submission`, remote `origin https://github.com/ZJoker10/study-copilot`; remote branch `origin/competition/zyrelyx` exists. History was not rewritten or force-pushed.
- **Uncommitted changes:** README, `app/static/app.css`, `app/templates/index.html`, `app/static/favicon.svg` (new), `app/main.py`, `app/llm/gemini.py`, `tests/test_ui.py`, `tests/test_hardening.py`, `tests/test_core.py`, docs (FORGEHACKS_*, ARCHITECTURE, EVALUATION, archive moves/new README), evidence (forgehacks screenshots, archived old evidence + README), scripts (new), and seed files (already modified before this session: regenerated PDF timestamps/IDs, matching hashes, and reordered summary in `demo_course.json`; extracted text unchanged; `git checkout -- seed/` blocked by safety tooling; tests pass with modified seeds).
- **Zyrelyx-era historical records:** moved to `docs/archive/` and `docs/evidence/archive/`; labeled historical and excluded from active ForgeHacks material.
- **Tests:** 101 pytest passing, 36/36 deterministic synthetic evaluation, Ruff clean, `node --check app/static/app.js` clean.
- **Deployment:** `render.yaml` prepared for manual Render setup (free web service, `LLM_PROVIDER=groq`, `GROQ_API_KEY` sync:false, `COOKIE_SECURE=true`, `TRUST_PROXY=true`). No live deployment was performed or verified during this session — see README/`render.yaml` for manual steps and do not claim it is live unchecked.

## Submission Checklist (Manual — Before Deadline)

- [ ] Review the working-tree diff, then commit and push to the public GitHub repo (normal push; no history rewrite)
- [ ] Record and upload the public demo video (≤3 min) on YouTube/Vimeo
- [ ] Post eligibility disclosure/question in Devpost Discussions
- [ ] Verify `render.yaml` deployment (optional) and test the demo flow end-to-end on the deployed instance
- [ ] Re-run `env -u PYTHONPATH .venv/bin/python -m pytest`, `.venv/bin/ruff check .`, `node --check app/static/app.js` if any code changes
- [ ] Paste the short description and eligibility disclosure into the Devpost form; attach the thumbnail and screenshots
- [ ] Select track **AI + Education**, review the entry, and click Submit on Devpost
- [ ] Never submit under someone else's identity or claim organizer approval; the user must submit the entry

## Security & Limitations References

- Security review, fixes, and honest limitations: [FORGEHACKS_SECURITY_AUDIT.md](FORGEHACKS_SECURITY_AUDIT.md)
- Full test and browser verification results: [FORGEHACKS_TEST_REPORT.md](FORGEHACKS_TEST_REPORT.md)
- Rules and eligibility analysis: [FORGEHACKS_RULES_AND_ELIGIBILITY.md](FORGEHACKS_RULES_AND_ELIGIBILITY.md)
