# ForgeHacks December 2026 — Rules and Eligibility

**Event:** ForgeHacks December 2026
**Edition:** December 2026 (Online)
**Organizer:** ForgeHacks (fiscally sponsored by The Hack Foundation / Hack Club, 501(c)(3))
**Founders:** Ishaan Singh, Sushanth Punuru, Aarav Narayan
**Contact:** team@forgehacks.dev
**Discord:** https://discord.gg/HmS3CHYAv6 (site also shows https://discord.gg/RXENwZ5nc4)
**Instagram:** https://www.instagram.com/forge.hacks/

## Dates (ET)

| Milestone | Date & Time |
|---|---|
| Kickoff | Dec 19, 2026 12:00 PM ET |
| Submissions open / Building starts | Dec 20, 2026 12:00 PM ET |
| **Submission deadline** | **Dec 27, 2026 12:00 PM ET** |
| Judging | Dec 28 – Jan 2 |
| Winners announced | Jan 3, 2027 3:00 PM ET |
| Prizes delivered | by Jan 15, 2027 |

*Current date: Sat Dec 26 2026. Submission deadline is **12:00 PM ET tomorrow**.*

## Eligibility

- **Participants:** Current students (high school / undergrad / grad) worldwide, ages 13+
- **Under 18:** Parent/guardian permission required
- **Teams:** 1–4 members
- **Excluded:** Companies / professional organizations, organizers / judges / mentors, immediate family of organizers
- **One submission per team**

> *Nuance: This existing repo was built for **Zyrelyx Global AI Hackathon 2026** (commits dated 2026-12-24 through 2026-12-26). Those commit dates fall inside the ForgeHacks December event window (Dec 19–27, building starts Dec 20 12:00 PM ET), but the foundation pre-existed this ForgeHacks adaptation session and was prepared for another hackathon. Must disclose exact pre-existing vs new work honestly, flag dual-hackathon/eligibility risk as manual confirmation (post in Devpost Discussions), and not claim organizer approval.*

## Tracks (Pick Exactly One)

- **AI + Education**
- **AI for Social Good**
- **AI + Cybersecurity**
- **Open Innovation**

*Project also competes for overall 1st/2nd/3rd place across all tracks.*

## Judging Criteria (Equally Weighted)

1. **Real-World Impact & Relevance** — Does the project address a genuine problem? Is the target user clearly identified? Is the real-world impact credible?
2. **Technical Implementation & AI Use** — Quality of code / execution. How is AI used substantively (not just a wrapper)?
3. **Innovation & Creativity** — Novel approach, distinctive design, original angle.
4. **Execution & Completeness** — Features work as advertised. End-to-end flow. No critical gaps.
5. **Presentation & Communication** — README, demo video, docs, screenshots, architecture diagram.

## Submission Requirements

| Requirement | Detail |
|---|---|
| **Title** | Short, descriptive title |
| **Short Description** | One-paragraph project summary |
| **Track Selection** | Exactly one of the four tracks |
| **Public Demo Video** | ≤3 minutes, hosted on YouTube / Vimeo / etc. |
| **GitHub Repo** | Source code with clear README (public or shared privately with `team@forgehacks.dev`) |
| **Written Description** | Must cover: problem / target users, technical approach + AI use, real-world impact, **and if built on an existing project — what was added during the hackathon** |
| **Screenshots / Architecture Diagram / Deployment Link** | Recommended (not strictly mandatory but strongly advised) |
| **Incomplete Submissions** | Missing video or code → ineligible |

> *Incomplete submissions missing video or code are ineligible.*

## Reuse / Pre-Existing Project Clause (From Official Rules)

> "Projects must be substantially created during the hackathon period. Pre-existing projects are not eligible unless the submission clearly states what was added during the event."

> "Your project must be mainly built during the hackathon. If you build on something that already exists, clearly explain what you added during the event."

> "Projects submitted to ForgeHacks Online 2026 (October) may not be resubmitted unless the submission clearly describes significant new work done during this event."

**Our Situation:** This repo has a pre-existing foundation built for Zyrelyx Global AI Hackathon 2026 (commits 2026-12-24 to 2026-12-26). The core code, database schema, FastAPI backend, PDF extraction pipeline, agent framework, Evidence Gate, synthetic evaluation suite (36/36 checks), 98-test pytest suite, and UI were already present at baseline (HEAD `37d75f4`). Those commit dates fall inside the ForgeHacks event window, but the foundation was prepared for another hackathon before this ForgeHacks adaptation session.

**What was added during this ForgeHacks adaptation session** (2026-12-26, committed on top of `37d75f4` in the final preparation pass):

- EMBER/INFERNO visual redesign of `app/static/app.css` and `app/templates/index.html` (deep charcoal surfaces, molten orange, amber/coral accents, verification states with labels and icons, reduced-motion support), plus `app/static/favicon.svg`, a fixed stray closing tag on `#trace-toggle`, and replacement of the lingering old-theme `SYSTEM_SCAN.EXE` heading with **Evidence Gate probe**
- Updated `tests/test_ui.py` invariants for the EMBER/INFERNO theme while keeping all functional/truthfulness assertions
- Three new regression tests (98 → 101 passing): malformed/non-object JSON returns 400 `BAD_JSON` on all JSON endpoints; question/answer length limits use the active settings object (the same helper is used for the upload cap, client-IP proxy trust, and cookie-secure checks); Gemini API key is sent in the `x-goog-api-key` header instead of the URL
- ForgeHacks documentation: `docs/FORGEHACKS_RULES_AND_ELIGIBILITY.md`, `FORGEHACKS_BASELINE.md`, `FORGEHACKS_SUBMISSION.md`, `FORGEHACKS_FINAL_CHECKLIST.md`, `FORGEHACKS_TEST_REPORT.md`, `FORGEHACKS_DEMO_SCRIPT.md`, `FORGEHACKS_SECURITY_AUDIT.md`, `FORGEHACKS_READINESS_REPORT.md`, `FORGEHACKS_ELIGIBILITY_DISCLOSURE.md`, `FORGEHACKS_DEPLOYMENT.md`
- Archival of Zyrelyx-era docs and evidence into `docs/archive/` and `docs/evidence/archive/` with historical labeling
- Identity artwork (`docs/evidence/forgehacks/forgehacks-identity.svg` + `forgehacks-thumbnail.png`), a dev-only deterministic demo server (`scripts/dev_demo_server.py`), a Playwright capture script (`scripts/capture_forgehacks_screenshots.py`), and 11 real UI screenshots in `docs/evidence/forgehacks/` (recaptured after the final label fix)
- README, `docs/ARCHITECTURE.md`, and `docs/EVALUATION.md` updates for the ForgeHacks identity, counts, and new docs

**Not changed this session:** core retrieval/verifier/planner/LLM algorithms, database schema, and the evaluation scenarios. The 36/36 deterministic evaluation and 98 pre-existing tests were re-run and still pass (101 total with the 3 new regression tests). Seed files were already modified before this session (regenerated PDF timestamps/IDs and matching `sha256` hashes plus reordered summary in `demo_course.json`; extracted PDF text is unchanged); they were deliberately left unstaged and are not part of the ForgeHacks commit. The committed `HEAD` seed files were verified to pass the seed/demo-course and API tests as well.

**Eligibility Risk:** The pre-existing foundation was built for a different hackathon. The rules require clear disclosure of what was added during the event. We flag this as a **manual confirmation item** — the user should post in the Devpost Discussions tab for the event to confirm eligibility, as the rules suggest questions about applicability should be discussed there. We do not claim organizer approval.

## Other Rules (From Official Rules)

- Open-source libraries, public datasets, pre-trained models allowed
- AI coding tools (e.g. Claude, Cursor, GitHub Copilot) allowed
- Code must be publicly viewable on GitHub
- All team members must be listed in the submission
- Teams retain IP; organizers/sponsors get a non-exclusive royalty-free showcase license
- No submissions lawful harm, IP-violating, or otherwise prohibited
- Questions about applicability → post in Devpost Discussions tab

## Evidence / Manual Confirmation Items

| Item | Status | Notes |
|---|---|---|
| **Pre-existing foundation disclosure** | ✅ Disclosed | Built for Zyrelyx Global AI Hackathon 2026 (Dec 24–26). See above. |
| **Devpost Discussions eligibility post** | ⚠️ Manual action pending | Draft copy and direct organizer question are in [FORGEHACKS_ELIGIBILITY_DISCLOSURE.md](FORGEHACKS_ELIGIBILITY_DISCLOSURE.md); **not posted**. User should review and post in Devpost Discussions. Do not claim organizer approval. |
| **ForgeHacks brand assets creation** | ✅ Done | EMBER/INFERNO CSS/template, `app/static/favicon.svg`, `docs/evidence/forgehacks/forgehacks-identity.svg` and `forgehacks-thumbnail.png`. |
| **Real screenshot capture** | ✅ Done | 11 real UI screenshots captured with headless Chromium against the dev-only deterministic demo server, recaptured after the final `Evidence Gate probe` label fix; zero console/page errors. See `docs/evidence/forgehacks/`. |
| **Demo video (≤3 min)** | ❌ Manual action pending | Not recorded; must be recorded/uploaded by the user before deadline. Updated script, recording checklist, and recommended title/description are in `docs/FORGEHACKS_DEMO_SCRIPT.md`. |
| **README / ARCHITECTURE / EVALUATION updates** | ✅ Done | Updated for ForgeHacks/EMBER identity and current counts (101 tests, 36/36 evaluation). |
| **Screenshots no Zyrelyx branding** | ✅ Done | Active ForgeHacks-facing material has no Zyrelyx branding; old docs/evidence archived under `docs/archive/` and `docs/evidence/archive/`. |
| **Render / live deployment verification** | ✅ Verified via auto-deploy | Existing service auto-deployed the pushed release (`build 69b8990`); health, updated HTML/CSS/favicon, and a live Groq smoke (ask/quiz/probe/grade) were verified. Free-tier `QUOTA_EXCEEDED` on the second grade is documented in [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md). No manual Render settings were changed. |

---
*Accessed via `webfetch` from `https://www.forgehacks.dev/`, `https://forgehacks-december-2026.devpost.com/`, and `https://forgehacks-december-2026.devpost.com/rules` on 2026-12-26.*
*Deadline: Dec 27, 2026 12:00 PM ET. This document will be superseded by `docs/FORGEHACKS_FINAL_CHECKLIST.md` and `docs/FORGEHACKS_READINESS_REPORT.md` in later phases.*