# ForgeHacks December 2026 — Final Checklist

**Deadline:** Dec 27, 2026, 12:00 PM ET  
**Current date:** Sat Dec 26 2026  
**Status:** `READY WITH MANUAL ACTIONS` (repository, CI, and deployment verified; only user-approval submission actions remain)

This checklist confirms what is complete in the repository and identifies the manual actions that remain before submission.

## ✅ Completed and Verified

- [x] **ForgeHacks rules and eligibility documented** — `docs/FORGEHACKS_RULES_AND_ELIGIBILITY.md` with official rules text, tracks, judging criteria, submission requirements, and explicit reuse/eligibility analysis.
- [x] **Eligibility disclosure draft prepared (not posted)** — `docs/FORGEHACKS_ELIGIBILITY_DISCLOSURE.md` contains a copy/paste Devpost Discussions post, a direct organizer question, a short "what was added" field version, and a manual-action checklist. No organizer approval is claimed.
- [x] **Baseline snapshot captured** — `docs/FORGEHACKS_BASELINE.md` captures the baseline git state, uncommitted changes, seed inventory, 98-test baseline, UI/docs/evidence inventory, and a post-baseline update note.
- [x] **Final repository audit completed** — inspected all modified/untracked/pre-existing files; fixed a genuine lingering branding defect (`SYSTEM_SCAN.EXE` heading → **Evidence Gate probe**), updated `tests/test_ui.py` and an `app.js` comment (no functional JS change), and recaptured all 11 screenshots.
- [x] **EMBER / INFERNO visual identity implemented** — Deep charcoal/near-black backgrounds, molten orange (`#ff6b35`), bright amber (`#f6ad55`/`#fbbf24`), hot coral (`#ff5252`), restrained red (`#e63946`/`#e53e3e`), warm off-white (`#f0f0f0`), and muted warm-grey (`#7a7a7a`). Verification states use warm green (`#48bb78`) for verified, coral/red for rejected, pending amber, and neutral grey, always paired with a text label/icon.
- [x] **UI redesign and brand cleanup** — `app/templates/index.html`, `app/static/app.css`, `app/static/favicon.svg`, theme-color, fixed stray closing tag on `#trace-toggle`, final label cleanup; `tests/test_ui.py` updated with functional/truthfulness assertions preserved.
- [x] **101 pytest tests passing** — Baseline 98 plus 3 regression tests (malformed/non-object JSON → 400, active question/answer limits, Gemini API key in header). Covers UI, agents, API, core, retrieval, Groq provider, hardening, health, demo course, and evaluation.
- [x] **36/36 deterministic synthetic evaluation** — All guardrail checks pass across 8 scenarios (`FakeLLMProvider`; not live-model accuracy).
- [x] **Ruff clean** — `.venv/bin/ruff check .` reports `All checks passed!`.
- [x] **JS syntax clean** — `node --check app/static/app.js` exits 0.
- [x] **ForgeHacks docs complete** — 10 active `docs/FORGEHACKS_*.md` files: `RULES_AND_ELIGIBILITY`, `BASELINE`, `SUBMISSION`, `FINAL_CHECKLIST`, `TEST_REPORT`, `DEMO_SCRIPT`, `SECURITY_AUDIT`, `READINESS_REPORT`, `ELIGIBILITY_DISCLOSURE`, `DEPLOYMENT`; plus `docs/archive/README.md` and `docs/evidence/archive/README.md`.
- [x] **Security and hardening audit completed** — `docs/FORGEHACKS_SECURITY_AUDIT.md` documents verified controls, three fixes (malformed JSON 400, active-settings lookups, Gemini key moved from URL to `x-goog-api-key` header), and honest limitations (in-memory rate limits, `TRUST_PROXY` assumptions, single-node SQLite, no accounts, no third-party pen test).
- [x] **Zyrelyx-era historical records archived and labeled** — Old docs moved to `docs/archive/` and old evidence to `docs/evidence/archive/` with historical banners/indexes; no Zyrelyx product branding in active ForgeHacks-facing material (the required eligibility disclosure remains in active ForgeHacks docs).
- [x] **Real screenshot capture** — 11 real UI screenshots plus `forgehacks-identity.svg` and `forgehacks-thumbnail.png` in `docs/evidence/forgehacks/`, captured with headless Chromium against the dev-only deterministic `scripts/dev_demo_server.py` with zero console/page errors; recaptured on 2026-12-26 after the final label fix. Not mockups.
- [x] **Demo package prepared (not uploaded)** — `docs/FORGEHACKS_DEMO_SCRIPT.md` updated against the actual UI: ≤3-minute script (2:50 target), storyboard, recording checklist, mandatory deterministic-demo disclosure, limitations narration, and recommended title/description/chapters. Live provider status documented (local `LLM_UNAVAILABLE`; hosted live smoke mostly succeeded then hit `QUOTA_EXCEEDED`).
- [x] **Clean release commit created and pushed** — `69b8990ff5d727ed18857688a35618dcc6c1df33` ("release: ForgeHacks EMBER identity, hardening, docs and evidence") pushed normally to `origin/main` at `https://github.com/ZJoker10/study-copilot`, followed by a docs-only commit recording final verification. No history rewrite, force-push, rebase, amend, tag move, or protected-metadata workaround. Pre-existing `seed/` modifications were deliberately left uncommitted.
- [x] **CI passed** — GitHub Actions CI run `51965161893` on `69b8990` completed with **success**.
- [x] **Deployment verified via auto-deploy** — Existing Render service `https://study-copilot-xd5s.onrender.com` auto-deployed the pushed release from `37d75f4` to `build 69b8990ff5d727ed18857688a35618dcc6c1df33`; `/healthz` 200, EMBER HTML/CSS/favicon verified, and a hosted live Groq smoke succeeded for ask/quiz/probe/one verified grade (the second grade hit `QUOTA_EXCEEDED`). Docs-only follow-up commits carry no app code changes and may auto-deploy the same app under a newer build hash. Full details and manual notes in `docs/FORGEHACKS_DEPLOYMENT.md`. No manual Render settings changed.

## ⚠️ Pending — Manual User Actions Before Deadline

These are intentionally left for explicit user approval; nothing was posted, uploaded, or submitted on the user's behalf.

- [ ] **Record and upload the public demo video (≤3 min, YouTube/Vimeo)** — Required by the rules; missing video makes a submission ineligible. Follow `docs/FORGEHACKS_DEMO_SCRIPT.md`. The deterministic local demo server is the recommended reliable one-take path and must be disclosed on screen and in the description ("deterministic demo responses — not a live LLM"). If recording live Groq instead, rehearse first because free-tier quota can produce `QUOTA_EXCEEDED`.
- [ ] **Post the eligibility disclosure in Devpost Discussions** — Copy/paste draft and direct organizer question are in `docs/FORGEHACKS_ELIGIBILITY_DISCLOSURE.md`. State the Zyrelyx foundation (Dec 24–26) and list what was added for ForgeHacks. Do not claim organizer approval until explicitly confirmed.
- [ ] **Submit the Devpost entry** — Select track **AI + Education**, paste the descriptions and eligibility disclosure, add the public repo (`https://github.com/ZJoker10/study-copilot`) and video links, upload the thumbnail (`docs/evidence/forgehacks/forgehacks-thumbnail.png`) and screenshots, optionally include the live URL (`https://study-copilot-xd5s.onrender.com/`), and submit under the user's own identity.

## 🔎 Optional Follow-Ups (Not Code Blockers)

- [ ] **Preserve the old Zyrelyx live demo if needed** — Pushing to `main` caused Render auto-deploy to replace the old `37d75f4` build with the ForgeHacks build. If the old live demo must remain available, use the Render dashboard to roll back/restore it or create a separate service; do not disrupt the ForgeHacks deployment unexpectedly.
- [ ] **Confirm Render dashboard settings** — `render.yaml` matches the expected live config (`LLM_PROVIDER=groq`, `GROQ_API_KEY` `sync:false`, `COOKIE_SECURE=true`, `TRUST_PROXY=true`, health `/healthz`). Do not set `LLM_PROVIDER=fake` or run `scripts/dev_demo_server.py` on Render.

## ❌ Blockers

- [ ] **None in code, tests, documentation, repo push, or deployment verification.** Remaining submission gates are the three manual user actions above (video, eligibility post, Devpost submit).

## Readiness Status

**`READY WITH MANUAL ACTIONS`**

- Repository, CI, hosted deployment, tests, docs, disclosure draft, demo package, security audit, and screenshot evidence are complete and verified.
- Remaining user-approval actions:
  1. Record and upload the public demo video.
  2. Post the eligibility disclosure/question in Devpost Discussions.
  3. Submit the Devpost entry under the user's identity.
- Completing those before Dec 27, 2026 12:00 PM ET is what makes the submission **READY**.

---
*This checklist is part of the ForgeHacks December 2026 submission package. See also: [FORGEHACKS_RULES_AND_ELIGIBILITY.md](FORGEHACKS_RULES_AND_ELIGIBILITY.md), [FORGEHACKS_BASELINE.md](FORGEHACKS_BASELINE.md), [FORGEHACKS_TEST_REPORT.md](FORGEHACKS_TEST_REPORT.md), [FORGEHACKS_DEMO_SCRIPT.md](FORGEHACKS_DEMO_SCRIPT.md), [FORGEHACKS_ELIGIBILITY_DISCLOSURE.md](FORGEHACKS_ELIGIBILITY_DISCLOSURE.md), [FORGEHACKS_DEPLOYMENT.md](FORGEHACKS_DEPLOYMENT.md), [FORGEHACKS_SECURITY_AUDIT.md](FORGEHACKS_SECURITY_AUDIT.md), [FORGEHACKS_READINESS_REPORT.md](FORGEHACKS_READINESS_REPORT.md).*
