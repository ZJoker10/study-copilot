# ForgeHacks December 2026 — Submission Preparation

## Project Overview

**Title:** Study Copilot — Evidence-Gated AI Study Assistant  
**Track:** AI + Education  
**Tagline:** Evidence-gated exam prep  
**Event:** ForgeHacks December 2026 (deadline Dec 27, 2026, 12:00 PM ET)

**Short Description:** Study Copilot turns lecture PDFs into cited answers, verified practice quizzes with rubric-based grading, an adaptive study plan with exact daily minute allocations, and a printable study guide. Every piece of generated content passes through an evidence gate: deterministic checks (verbatim quote-on-page citation verification, course scope, claim-to-citation mapping, rubric arithmetic) run first, and a fresh-context LLM judge runs only after they pass. Unsupported output is withheld or dropped, rejected grades are never saved, and every decision is recorded in structured trace events.

**What was built during this ForgeHacks adaptation session (2026-12-26):** EMBER/INFERNO visual redesign (`app/static/app.css`, `app/templates/index.html`, `app/static/favicon.svg`), final replacement of the lingering `SYSTEM_SCAN.EXE` label with **Evidence Gate probe**, updated UI truthfulness/theme tests, three security-hardening regression tests and fixes (malformed JSON → 400, active-settings limits, Gemini API key in header), ForgeHacks documentation and eligibility-disclosure draft, archival of Zyrelyx-era docs/evidence, identity artwork, 11 real UI screenshots (recaptured after the final label fix), and a deterministic local demo/capture flow (`scripts/dev_demo_server.py`, `scripts/capture_forgehacks_screenshots.py`). The release commit `69b8990` was pushed to `origin/main` and the existing Render service auto-deployed it; see [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md).

## Eligibility Disclosure

This project has a pre-existing foundation built for **Zyrelyx Global AI Hackathon 2026** (commits dated 2026-12-24 through 2026-12-26; repository HEAD at baseline `37d75f4`). The core code, database schema, FastAPI backend, PDF extraction pipeline, agent framework, Evidence Gate, synthetic evaluation suite (36/36 checks), 98-test pytest suite, and UI were originally developed for that earlier hackathon.

During the ForgeHacks December 2026 adaptation session the following new work was added (committed on top of `37d75f4` as release commit `69b8990ff5d727ed18857688a35618dcc6c1df33`, then pushed to `origin/main`):

- **EMBER / INFERNO visual identity redesign** — deep charcoal/near-black backgrounds, molten orange (`#ff6b35`), bright amber, hot coral, restrained red, warm off-white text, muted warm-grey secondary text; verification states use warm green (verified), coral/red (rejected), pending amber, and neutral grey, always with a text label/icon in addition to color. The lingering `SYSTEM_SCAN.EXE` heading was replaced with **Evidence Gate probe** and the 11 screenshots were recaptured afterward.
- **Favicon and identity artwork** — `app/static/favicon.svg`, `docs/evidence/forgehacks/forgehacks-identity.svg`, `docs/evidence/forgehacks/forgehacks-thumbnail.png`.
- **UI test updates and three new regression tests** — 98 → 101 passing tests (malformed/non-object JSON 400 handling; active-settings question/answer limits, with the same helper used for upload/proxy/cookie checks; Gemini API key sent via `x-goog-api-key` header).
- **Small hardening fixes** — `app/main.py` `_json_body` validation, active-settings lookups, `app/llm/gemini.py` key header.
- **ForgeHacks-specific documentation** — `FORGEHACKS_RULES_AND_ELIGIBILITY.md`, `FORGEHACKS_BASELINE.md`, `FORGEHACKS_SUBMISSION.md`, `FORGEHACKS_FINAL_CHECKLIST.md`, `FORGEHACKS_TEST_REPORT.md`, `FORGEHACKS_DEMO_SCRIPT.md`, `FORGEHACKS_SECURITY_AUDIT.md`, `FORGEHACKS_READINESS_REPORT.md`, `FORGEHACKS_ELIGIBILITY_DISCLOSURE.md`, `FORGEHACKS_DEPLOYMENT.md`; README/ARCHITECTURE/EVALUATION updates.
- **Archival of Zyrelyx-era docs and evidence** — moved to `docs/archive/` and `docs/evidence/archive/` with historical labels; not active ForgeHacks material.
- **Real screenshot capture** — deterministic dev-only demo server + Playwright capture script, producing 11 real UI screenshots in `docs/evidence/forgehacks/` with zero console/page errors.

**Not rewritten in this session:** core retrieval/verifier/planner/LLM behavior and database schema. The pre-existing 36/36 deterministic evaluation and 98 baseline tests were re-run and still pass (101 total with the new tests). Pre-existing seed-file modifications (regenerated PDF timestamps/IDs, matching hashes, reordered summary) were deliberately not staged; the committed `HEAD` seed files also pass the seed/demo and API tests.

> **Eligibility risk:** the pre-existing foundation was built for a different hackathon. ForgeHacks rules require clear disclosure of what was added during the event. A copy/paste discussion post and a direct question for organizers are ready in [FORGEHACKS_ELIGIBILITY_DISCLOSURE.md](FORGEHACKS_ELIGIBILITY_DISCLOSURE.md); **it has not been posted**. Do not claim organizer approval or assume disclosure alone guarantees eligibility.

## Submission Requirements Checklist

| Requirement | Status | Notes |
|---|---|---|
| **Title** | ✅ Ready | Study Copilot — Evidence-Gated AI Study Assistant |
| **Short description** | ✅ Ready | Paragraph above; adapt for the Devpost field |
| **Track selection** | ✅ Ready | AI + Education |
| **Public demo video (≤3 min)** | ⚠️ Manual action | Not recorded or uploaded. Updated script/storyboard, recording checklist, and recommended title/description are in `docs/FORGEHACKS_DEMO_SCRIPT.md`. The deterministic local demo is the recommended one-take path (with on-screen disclosure); hosted live Groq works but hit `QUOTA_EXCEEDED` on a second grade during smoke checks. Upload to YouTube/Vimeo and add the link on Devpost. Incomplete without it. |
| **GitHub repo with updated code** | ✅ Ready (verified) | Release commit `69b8990ff5d727ed18857688a35618dcc6c1df33` was pushed normally to `origin/main` at `https://github.com/ZJoker10/study-copilot`; a follow-up docs commit records final verification. CI run `51965161893` succeeded. No force-push, rebase, or history rewrite was performed. |
| **Written description** | ✅ Ready | Covers problem/target users, technical approach + AI use, real-world impact, and what was added during the event (above) |
| **Screenshots / identity assets** | ✅ Ready | 11 real screenshots (recaptured after final label fix) + identity SVG + 1200×630 thumbnail in `docs/evidence/forgehacks/` |
| **Architecture diagram** | ✅ Ready | Mermaid diagrams in `README.md` and `docs/ARCHITECTURE.md` |
| **ForgeHacks docs** | ✅ Ready | 10 active `docs/FORGEHACKS_*.md` files plus `docs/archive/README.md` and `docs/evidence/archive/README.md` |
| **Live deployment link (recommended)** | ✅ Verified | Existing Render service auto-deployed the pushed release (`build 69b8990`; later docs-only commits may report their own build hash with the same app); `/healthz`, updated HTML/CSS/favicon, and a live Groq smoke (ask, quiz, probe, one verified grade; second grade hit `QUOTA_EXCEEDED`) were verified — see [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md). No manual Render settings changed. |
| **Devpost Discussions eligibility post** | ⚠️ Manual action | Draft is ready in [FORGEHACKS_ELIGIBILITY_DISCLOSURE.md](FORGEHACKS_ELIGIBILITY_DISCLOSURE.md); **not posted**. User should review and post; do not claim approval. |

## Repository State

- **Git:** branch `main` tracking `origin/main` at `https://github.com/ZJoker10/study-copilot`. Release commit `69b8990ff5d727ed18857688a35618dcc6c1df33` ("release: ForgeHacks EMBER identity, hardening, docs and evidence") is pushed, followed by a docs-only commit recording final verification/deployment status; both refs were verified equal via `git ls-remote origin refs/heads/main` after push. Tags `backup-before-final` and `v1.0-submission` were not moved; remote branch `origin/competition/zyrelyx` remains at `37d75f4`. History was not rewritten or force-pushed.
- **Remaining local modifications:** the five pre-existing `seed/` files (regenerated PDF timestamps/IDs, matching hashes, reordered summary in `demo_course.json`; extracted text unchanged) remain uncommitted and were deliberately not staged. The committed `HEAD` seed files pass the demo-course and API tests.
- **Zyrelyx-era historical records:** moved to `docs/archive/` and `docs/evidence/archive/`; labeled historical and excluded from active ForgeHacks material.
- **Tests:** 101 pytest passing, 36/36 deterministic synthetic evaluation, Ruff clean, `node --check app/static/app.js` clean, GitHub Actions CI success on `69b8990`.
- **Deployment:** existing Render service (`https://study-copilot-xd5s.onrender.com/`) auto-deployed `69b8990` from `main`; `render.yaml` config (`LLM_PROVIDER=groq`, `GROQ_API_KEY` sync:false, `COOKIE_SECURE=true`, `TRUST_PROXY=true`, health `/healthz`) matches. Live Groq is quota-limited on the free tier; do not set `LLM_PROVIDER=fake` or run the local demo server on Render. Details in [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md).

## Submission Checklist (Manual — Before Deadline)

- [x] Review, commit, and push to the public GitHub repo (done: `69b8990` plus follow-up docs commit; normal push, no history rewrite) — CI success
- [x] Verify deployment: existing Render service auto-deployed the new build; hosted build/assets and live smoke checked (free-tier quota limitation documented) — see [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md)
- [ ] Record and upload the public demo video (≤3 min) on YouTube/Vimeo (use `docs/FORGEHACKS_DEMO_SCRIPT.md`; deterministic demo with disclosure recommended)
- [ ] Review and post eligibility disclosure/question in Devpost Discussions (`docs/FORGEHACKS_ELIGIBILITY_DISCLOSURE.md`) — do not claim approval
- [ ] Re-run `env -u PYTHONPATH .venv/bin/python -m pytest`, `.venv/bin/ruff check .`, `node --check app/static/app.js` if any code changes
- [ ] Paste the short description, eligibility disclosure, and live URL into the Devpost form; attach the thumbnail and screenshots
- [ ] Select track **AI + Education**, review the entry, and click Submit on Devpost (user action only)
- [ ] Never submit under someone else's identity or claim organizer approval; the user must submit the entry

## Security & Limitations References

- Security review, fixes, and honest limitations: [FORGEHACKS_SECURITY_AUDIT.md](FORGEHACKS_SECURITY_AUDIT.md)
- Full test and browser verification results: [FORGEHACKS_TEST_REPORT.md](FORGEHACKS_TEST_REPORT.md)
- Rules and eligibility analysis: [FORGEHACKS_RULES_AND_ELIGIBILITY.md](FORGEHACKS_RULES_AND_ELIGIBILITY.md)
