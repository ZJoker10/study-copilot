# Study Copilot — Devpost Final Checklist

> **Historical archive — Zyrelyx Global AI Hackathon 2026, not active ForgeHacks December 2026 material.** See [README.md](README.md) in this folder for the active ForgeHacks documentation. Links to removed competition-era docs are not maintained.

**Prepared:** 2026-12-26<br>
**Use with:** [`DEVPOST_SUBMISSION.md`](DEVPOST_SUBMISSION.md)<br>
**Official deadline:** 2026-12-31 20:45 IST / 15:15 UTC / 10:15 EST (verify the time shown on Devpost before submitting)<br>
**Current assessment:** Submission copy is ready. No external blocker remains: the walkthrough video was verified public and playable when checked logged out on 2026-12-26 11:35–11:41 UTC. Complete the remaining manual items in §3 (team/entrant fields, screenshot upload, eligibility confirmation, final logged-out spot-check) before clicking Submit.

> **Do not mark this ready until the manual items in §3 are completed.** The live app itself responded successfully during preparation: `GET /health` returned HTTP 200 at 2026-12-26 11:41 UTC with `build: 758391c93271675ee7cdd784cd59b041d925fb17`; `GET /` returned HTTP 200 (16,542 bytes); a fresh `/api/state` returned the empty-first state.

---

## 1. Current verification snapshot

| Item | Observed result | Scope / note |
|---|---|---|
| Live app health | **HTTP 200**, `status: ok`, `version: 1.0.0`, `build: 758391c93271675ee7cdd784cd59b041d925fb17` at 2026-12-26 11:41 UTC | Render free tier can still cold-start or fail temporarily; this is a point-in-time check, not an uptime guarantee. |
| Live root and empty state | `GET /` HTTP 200 (16,542 bytes); fresh-cookie `GET /api/state` returned `empty: true`, `needs_upload: true`, `max_upload_bytes: 52428800`, 0 documents, 0 examples | Read-only check; no live model call was made during preparation. |
| Deployed code identity | `HEAD` = `758391c`; `git diff 381c800..HEAD -- app tests render.yaml` is empty | `758391c` is documentation-only on top of code/test commit `381c800`. |
| Live E2E evidence | Passed on deployed build `373a050` (application/test code = `381c800`) in a fresh incognito Playwright context, 2026-12-26 00:36–00:38 UTC | One demo-course flow: probe REJECTED, ask VERIFIED, 2-question quiz, wrong-answer grade `0 / 6 · GRADE VERIFIED` with plan v2, study-guide PDF, reset; 0 console/page/network/HTTP errors; observed live model `openai/gpt-oss-20b`. Small sample, not a benchmark and not a deployed upload test. |
| Local automated gates | Rerun during preparation: **98 passed**; Ruff clean; `node --check app/static/app.js` clean; `git diff --check` clean | Effective code/test state = `381c800`. |
| Synthetic evaluation | **36 / 36 checks across 8 scenarios**; fresh JSON and Markdown reports byte-identical to committed reports | `FakeLLMProvider`, offline; guardrail/workflow invariants, **not live-model accuracy**. |
| CI | GitHub Actions runs `51873522035` (`758391c`) and `51869864943` (`381c800`) completed with `success` | Verified in GitHub CLI during preparation. |
| Walkthrough video | `https://youtu.be/UOUmSUlr9lo` is **public/playable when checked logged out** at 2026-12-26 11:35–11:41 UTC: watch page HTTP 200, `playabilityStatus: OK`, `playableInEmbed: true`, `isPrivate: false`, `isUnlisted: false`; title `Study Copilot — Evidence-Gated AI Study Assistant | Live Hackathon Demo`; channel `Zeyad Kandil`; 134 s reported duration; oEmbed HTTP 200; thumbnail HTTP 200 | Local source file is 133.6 s; YouTube rounds to 134 s. Recheck logged-out playback right before submitting in case visibility changes. |
| Repository state | Branch `competition/zyrelyx` at `758391c`; working tree has local README documentation edits (tagline, public video status, demo link), two new Devpost helper docs, and seven screenshot copies under `docs/evidence/devpost_screenshots/` (all uncommitted); `docs/ORGANIZER_EMAIL_DRAFT.eml:OECustomProperty` is an untracked user artifact left untouched | `origin/main` and `origin/competition/zyrelyx` still show `758391c`. Commit/push the README edit if the public README must match; upload screenshots to Devpost from the local copies. No commit/push was performed during preparation. |
| Eligibility | Entrant states eligibility has been resolved | No organizer correspondence is quoted in the repository or in the submission copy. Keep your records; do not claim written approval unless you have it. |

---

## 2. Devpost field map and copy sources

Use the exact values in [`DEVPOST_SUBMISSION.md`](DEVPOST_SUBMISSION.md). Note that Devpost uses the supplied tagline **“Evidence-Gated AI Study Assistant”**; older repository docs use the working tagline “Exam prep that fact-checks itself.”

| Devpost field / section | What to enter | Source | Status |
|---|---|---|---|
| Project name | `Study Copilot` | Submission doc §A / field table | Ready |
| Tagline | `Evidence-Gated AI Study Assistant` | Submission doc §B / field table | Ready |
| Short description / elevator pitch | Use the central-message sentence and short description from the field table | Submission doc field table | Ready |
| About the project — Inspiration | Section C | Submission doc §C | Ready; project voice |
| About the project — What it does | Section D | Submission doc §D | Ready |
| About the project — How we built it | Section E | Submission doc §E | Ready |
| Innovation / differentiator | Section F | Submission doc §F | Ready |
| Challenges | Section G | Submission doc §G | Ready |
| Accomplishments | Section H | Submission doc §H | Ready; metrics scoped |
| What we learned | Section I | Submission doc §I | Ready |
| What's next | Section J | Submission doc §J | Ready; future work labeled |
| Live app URL | `https://study-copilot-xd5s.onrender.com/` | Field table / links | Ready; verified logged out |
| Repository URL | `https://github.com/ZJoker10/study-copilot` | Field table / links | Ready; verified logged out (local README doc edits pending entrant commit/push) |
| Video URL | `https://youtu.be/UOUmSUlr9lo` | Field table / links | Ready; verified public/playable logged out 2026-12-26 |
| Built With | Copy the full list from the “Built With” section | Submission doc | Ready; paste all items |
| How we tested | Tested section | Submission doc | Ready; keep synthetic/live scopes |
| Limitations | Limitations section | Submission doc | Ready |
| Screenshots / gallery | Recommended live frames in §4 | Local `docs/evidence/devpost_screenshots/` (byte-identical copies verified) | Upload manually to Devpost |
| Thumbnail | Suggested hero: `docs/evidence/devpost_screenshots/03_probe_rejected.png` | §4 | Choose/upload manually |
| Team members | `[TO COMPLETE — solo or list 1–4 members]` | Devpost form | **Manual** |
| Categories / tags | Choose only accurate options shown in Devpost | Devpost form | **Manual** |
| Eligibility / entrant attestations | Entrant confirms; keep supporting records | Entrant | **Manual confirmation** |
| Submit confirmation | Save screenshot/email and public project URL | Devpost | **After submit** |

**Narrative voice:** The draft mostly uses project voice (“Study Copilot”, “the project”) and a few “we” passages; it does not assert a team size. Switch “we” to “I” if entering solo, or keep “we” for a team, only if accurate.

---

## 3. Remaining manual items before Submit

- [ ] **Final logged-out video spot-check.** The video is already public and playable per logged-out metadata checked on 2026-12-26 11:35–11:41 UTC (`https://youtu.be/UOUmSUlr9lo`: watch page `OK`, not private/unlisted, oEmbed 200, 134 s reported, channel `Zeyad Kandil`). Open it once more in a private/logged-out window and confirm audio, picture, and length (local file 2:13.6) still play without login.
- [ ] **Complete team / member fields.** Decide solo vs team (1–4 members), list every member on Devpost if applicable, and confirm the one-entry/one-team rule. The narrative does not assert a team size.
- [ ] **Confirm entrant eligibility details and retain records.** The entrant reports eligibility is resolved. No organizer reply or approval wording is in the repository; do not invent or quote one. Keep any written confirmation for yourself in case the organizers ask.
- [ ] **Confirm original-work and attribution disclosures.** Paste the complete Built With list (including optional Gemini, Google Fonts, Groq, models, and tooling). Confirm the asset/attribution statements are accurate for your entry.
- [ ] **Upload screenshots and choose thumbnail.** The verified copies are already in `docs/evidence/devpost_screenshots/`; upload them to Devpost in the recommended order (§4) with captions and select `03_probe_rejected.png` as the hero/thumbnail unless you prefer another.
- [ ] **Run the final logged-out link check.** Live app loads (allow about a minute for Render cold start), repo is public and README renders, all linked docs resolve, video plays, and no secrets or private data are visible.
- [ ] **Commit and push the README/documentation updates (entrant action).** The local README now matches the submission tagline `Evidence-Gated AI Study Assistant`, links the public YouTube demo, and reflects the public-video status, but `origin/main` still points at `758391c` with the older README text until you commit and push. No commit/push was performed during preparation. Optionally also commit `docs/DEVPOST_SUBMISSION.md`, `docs/DEVPOST_FINAL_CHECKLIST.md`, and `docs/evidence/devpost_screenshots/` so repository links match the local helper artifacts.
- [ ] **Review the “Do not claim” list (§7).** Ensure any edits to the Devpost story preserve the scope of tests and verification claims.
- [ ] **Submit before the deadline and save confirmation.** Record timestamp, confirmation screenshot/email, and the public Devpost URL.

---

## 4. Screenshots to upload

These live frames were captured during the live E2E/walkthrough on deployed build `373a050` (application/test code `381c800`) and include the walkthrough evidence banner and captions. They are 1440×1000 PNGs. **Keep the build/model labels intact** — they are honest evidence of when and how the screenshots were captured. The verified copies are in `docs/evidence/devpost_screenshots/` (copied byte-for-byte from `/tmp/opencode/live_walkthrough_shots/`; SHA-256 and dimensions matched); upload those local copies to Devpost.

| Order | File | Suggested Devpost caption | Notes |
|---:|---|---|---|
| 1 | `docs/evidence/devpost_screenshots/03_probe_rejected.png` | **Hero/thumbnail:** The fact-checker rejects a deliberately false claim paired with a real PDF quote. | Best single image for the Evidence Gate; shows REJECTED, real quote, and trace/UI context. |
| 2 | `docs/evidence/devpost_screenshots/06_ask_source.png` | A verified answer opens the exact source page with the supporting sentence highlighted. | Shows the source modal, highlighted quote, and surrounding UI. |
| 3 | `docs/evidence/devpost_screenshots/07_quiz_question.png` | Quiz questions carry page citations and pass the evidence gate before they are shown. | Shows the 2-question quiz, first question, and citations. |
| 4 | `docs/evidence/devpost_screenshots/08_grade_plan.png` | A deliberately wrong answer is graded `0 / 6 · GRADE VERIFIED`, with missing points and an updated plan v2. | Core closed-loop proof: checking, feedback, and adaptation. |
| 5 | `docs/evidence/devpost_screenshots/09_plan.png` | The adaptive study plan shows signed minute changes and topic mastery after the quiz. | Shows plan versioning and mastery. |
| Optional 6 | `docs/evidence/devpost_screenshots/02_demo.png` | The three-pane study desk with the original CS 210 demo course. | Good product overview; if your gallery has a strict limit, keep the five above first. |
| Optional 7 | `docs/evidence/devpost_screenshots/01_empty.png` | Empty-first start: upload your own PDF or try the demo course. | Useful if onboarding/empty-first UX is a priority. |

**Not recommended as primary uploads:** `docs/fact-checker-rejection.png` and `docs/plan-change.png` are already in the repository from an earlier `main` @ `8a92a46` capture. Keep them as repo documentation; the live frames above show the current honest UI copy and live build/model labels.

---

## 5. Suggested judge journey and demo notes

Full copy is in [`DEVPOST_SUBMISSION.md`](DEVPOST_SUBMISSION.md#try-it-out-and-suggested-judge-journey). Summary:

### 60-second proof (fact-checker)

1. Open `https://study-copilot-xd5s.onrender.com/`. If the free-tier service was asleep, allow up to about a minute. Confirm the empty-first screen with **Upload your PDF** and **Try the demo course**.
2. Click **Try the demo course** (or **Test the fact-checker**, which activates the demo).
3. In **Study tools**, click **Test the fact-checker**. Read **REJECTED** and why: the claim is deliberately false, the quote is real, and the judge finds the claim unsupported.
4. Click citation **[1]** to view the exact lecture page with the quoted sentence highlighted. Open **Show full timeline** under **How this was checked**.

### 3-minute full loop (ask → quiz → grade → plan → export)

1. Ask *“What edge weights does Dijkstra’s algorithm require?”* or click a suggested question. Expect **VERIFIED**, numbered citations, clickable highlighted source, and trace steps.
2. In **Quiz**, choose 2 questions, click **Generate quiz**, answer one deliberately wrong (for example: “Any weights work, including negative ones.”), and submit.
3. Expect a score such as **0 / 6**, **GRADE VERIFIED**, the scope note (“This checks the grading, not whether your answer was right.”), what was missing, where to read, and plan **v2** with signed minute deltas.
4. Check **Study plan**, then click **Download summary PDF** in Study tools.
5. Click **Reset workspace** to return to empty-first.

### What to expect during a live demo

- **Cold start:** Render's free tier can take about a minute to wake.
- **Free-tier pacing:** a multi-call workflow may show a real countdown/429 wait (about 62 seconds was observed before grading in the live E2E). Do not refresh mid-run; the UI shows live trace progress and elapsed time.
- **Cached demo results:** a repeated identical demo ask or probe is intentionally cache-served and labeled `Checked · cached demo result (no fresh model or verifier call)`. **Reset workspace** returns to empty and clears the demo cache. Use your own course/PDF for a fresh generation if desired.
- **Fact-checker switching:** the probe always runs on the demo course; if a user course is active, the app switches to the demo course. The uploaded course's contents remain untouched.
- **Own PDF upload:** text-based PDFs only, up to 50 MB, 100 pages, and 5 documents per course. Scanned PDFs without extractable text are rejected. Uploading from empty or from the demo starts a new user course; uploading while a user course is active adds to it. Do not upload confidential material to the public free-tier deployment because its disk is ephemeral.
- **Quota exhaustion:** if provider retries are exhausted, the app shows a clear error rather than faking a result; cached demo results may remain available.
- **No fake rejection:** the fact-checker's contradiction is deliberate, but the quote is real and goes through the same pipeline. Provider failure shows an error, not a fabricated rejection.

---

## 6. Final fact-check matrix

Use this to verify every claim in the Devpost copy before submitting.

> **Historical repository status note:** `docs/OVERNIGHT_FINAL_AUDIT.md`, `docs/SUBMISSION_CHECKLIST.md`, and the pushed README at `758391c` were written before the YouTube verification and still describe the walkthrough as local/not uploaded; the pushed README also uses the older working tagline. The local README edit fixes the tagline, demo link, and public-video status, but remains uncommitted. Do not cite those older lines as current video status.

| Claim | Evidence checked during preparation | Scope / caveat |
|---|---|---|
| Live app is reachable | `GET /health` HTTP 200 at 2026-12-26 11:41 UTC, build `758391c...`; root HTTP 200 (16,542 bytes); fresh `/api/state` empty-first | Point-in-time check; free-tier cold starts/outages possible. Do not claim uptime/high availability. |
| Deployed build includes the tested app/test code | `HEAD` `758391c`; `git diff 381c800..HEAD -- app tests render.yaml` empty; `373a050` and `758391c` are docs-only over `381c800` | Live E2E ran on `373a050`, not on `758391c`; app/test code is identical. |
| Automated tests | 98 passed locally on effective code `381c800`; Ruff clean; JS syntax clean; CI success for `758391c` (run `51873522035`) and `381c800` (run `51869864943`) | 1 upstream Starlette/FastAPI TestClient deprecation warning; no failures. Not a guarantee against all bugs. |
| Synthetic evaluation | 36 / 36 across 8 scenarios; JSON/MD byte-identical to committed reports | `FakeLLMProvider`, offline; tests guardrail/workflow invariants only. **Never describe as live-model accuracy or a benchmark.** |
| Real lecture PDF browser test | Local Playwright + source-driven Fake provider; `L07_linear_classifiers.pdf` and `L12_ann.pdf`; desktop 1440×1000 + mobile 390×844; no console/page/network/HTTP errors | Local Fake provider only; not live Groq; uploaded-PDF flows not re-run live on Render. |
| Live incognito E2E | 2026-12-26 00:36–00:38 UTC on deployed build `373a050` (code `381c800`); no interception/staging; demo cache cleared; probe REJECTED 1.425 s; ask VERIFIED 1.910 s; quiz 12.408 s; wrong grade `0/6 GRADE VERIFIED` 18.687 s after ~62 s token-window wait; plan v2; 6,708-byte PDF; reset; 0 console/page/network/HTTP errors | One small demo-course run; not a benchmark; observed live model `openai/gpt-oss-20b`; includes one rejected-and-repaired grade draft and one real wait. |
| Fact-checker behavior | Deliberately false Dijkstra claim paired with a real Lecture 4, p. 4 quote; deterministic quote check passes; judge rejects contradiction; no repair on probe | Not a natural generation failure and not a deterministic-only rejection. Needs a live judge call. |
| Live model | Observed `openai/gpt-oss-20b` in the live E2E trace/`model_used`; `render.yaml` declares `openai/gpt-oss-120b` with 20b fallback | Render environment/dashboard was not inspected; disclose observed model, do not assert why the manifest differs. |
| Gemini support | `GeminiProvider` exists in `app/llm/gemini.py`; env-switchable; default config name `gemini-3.5-flash-lite` | Optional provider only; **not used in the live demo**. Retrieval does not use embeddings/Gemini embeddings. |
| Fake provider | Queue-based deterministic `FakeLLMProvider` for tests, evaluation, and offline development | Test-only; never describe as a live model or production fallback for real answers. |
| Atomic / idempotent grades | Grade writes mastery, plan version/change, answer, and result in one `BEGIN IMMEDIATE` transaction; optional `submission_id`/`Idempotency-Key` replay returns stored result with `duplicate: true` and no new model call | Idempotency is optional and client-provided; dedup scope is `(question_id, submission_key)`. Tested with rollback/idempotency cases. |
| Full-gate quiz repair | Each rejected quiz draft gets one repair; repaired drafts are rechecked with the full batch verification gate (not answer-only) | A quiz can return fewer verified questions than requested; withheld if fewer than 2 survive. UI shows notice. |
| Structured traces / operations | Trace events carry kind, attempt, status, latency, issues, verification details, model metadata; async runs; `RUN_DEADLINE_S`; bounded LRU demo cache; security headers/CSP; Origin check; upload validation; sanitized errors; safe build ID | Single-process prototype limits remain: 2 workers, process-local cache/rate limits, no cancel endpoint. |
| Walkthrough video | Local final file: 2:13.6, H.264 1440×1000, 25 fps, AAC narration; unedited real-time live session (128.6 s) + 5 s closing card; synthetic narration; labeled URL/build/observed model. YouTube logged-out check 2026-12-26 11:35–11:41 UTC: `https://youtu.be/UOUmSUlr9lo` watch page HTTP 200, `playabilityStatus: OK`, `isPrivate: false`, `isUnlisted: false`, `playableInEmbed: true`, title `Study Copilot — Evidence-Gated AI Study Assistant | Live Hackathon Demo`, channel `Zeyad Kandil`, 134 s reported, oEmbed HTTP 200, thumbnail HTTP 200 | YouTube reports 134 s (rounded; local file 133.6 s). Public status is point-in-time; recheck before submit. |
| Eligibility | Entrant states eligibility is resolved | No organizer approval text exists in repo; do not quote or invent one. Keep records. |

---

## 7. “Do not claim” list

Do not write or imply any of the following in the Devpost submission, edits, or comments:

- “Perfect accuracy,” “zero hallucinations,” “guaranteed truth,” “guaranteed correct answers,” or “human-equivalent grading.”
- That deterministic quote checks prove semantic truth, or that course summaries are semantically verified.
- That the synthetic 36/36 evaluation is live-model accuracy, a benchmark, or statistical evidence.
- That the deployed live E2E covered uploaded PDFs, multiple asks, or broad model quality; it covered one small demo-course flow.
- That Gemini was used in the live demo; it is an optional implemented provider only.
- That the app has production-grade persistent storage, horizontal scalability, accounts, OCR, embeddings/vector retrieval, or a cancellation endpoint.
- That the live service is always up or immune to free-tier cold starts/rate limits.
- That the model configuration is verified in Render; only the observed live trace model is known.
- That the fact-checker uses a “generation failure” or fake error; it is a deliberate false claim paired with a real quote.
- That every judge gets a fresh model call for repeated demo asks/probes; cached demo results are labeled.
- That organizers approved eligibility, or any quotation of organizer correspondence unless you have saved written confirmation and intentionally include it.
- Any invented personal story, user count, testimonial, metric, or achievement.
- “Revolutionary AI,” “Industry-leading,” “World's first,” or similar unsupported superlatives.

Safe framing: “designed to withhold or reject unsupported output under tested conditions,” “makes verification decisions visible and traceable,” “small-sample live E2E,” “synthetic guardrail evaluation.”

---

## 8. Final pre-submit and post-submit checklist

### Before submitting

- [ ] Video still public/playable logged out at `https://youtu.be/UOUmSUlr9lo` (verified public 2026-12-26 11:35–11:41 UTC); final spot-check done.
- [ ] Devpost project name: `Study Copilot`.
- [ ] Devpost tagline: `Evidence-Gated AI Study Assistant`.
- [ ] Narrative sections C–J pasted/adapted accurately; any “I/we” edits match actual team.
- [ ] Live app URL opens logged out; cold-start behavior is acceptable and disclosed.
- [ ] Repository URL opens logged out; README and linked docs render; license visible; no secrets.
- [ ] Built With list is complete (including optional Gemini, Google Fonts, models, Render, GitHub Actions).
- [ ] Screenshots uploaded; hero/thumbnail chosen; captions/alt text accurate; no stale or cropped-off build/model labels.
- [ ] Team/member fields complete; eligibility/entrant details confirmed; records retained.
- [ ] Fact-check matrix §6 reviewed; “Do not claim” list §7 respected.
- [ ] Submission confirmation plan ready (screenshot/email); deadline checked in your local time zone.

### After clicking Submit

- [ ] Save confirmation screenshot/email and public Devpost project URL.
- [ ] Open the public Devpost page in a logged-out window and verify live app, repo, video, and screenshots.
- [ ] Keep any eligibility records and organizer correspondence separately.
- [ ] Do not edit the submission after the deadline unless the organizers' rules allow it.

### Action log (fill as you complete)

| Action | Owner | Date/time UTC | Result / link |
|---|---|---|---|
| Final logged-out video spot-check (already public) |  |  |  |
| Complete team/entrant fields |  |  |  |
| Upload screenshots and set thumbnail |  |  |  |
| Final logged-out link check |  |  |  |
| Submit on Devpost and save confirmation |  |  |  |

---

## 9. Quick links

- Live app: https://study-copilot-xd5s.onrender.com/
- Repository: https://github.com/ZJoker10/study-copilot
- Video: https://youtu.be/UOUmSUlr9lo (public; verified logged out 2026-12-26 11:35–11:41 UTC)
- Submission narrative: [`docs/DEVPOST_SUBMISSION.md`](DEVPOST_SUBMISSION.md)
- Live E2E report: [`docs/LIVE_E2E_2026-12-26.md`](LIVE_E2E_2026-12-26.md)
- Overnight final audit: [`docs/OVERNIGHT_FINAL_AUDIT.md`](OVERNIGHT_FINAL_AUDIT.md)
- Evaluation methodology: [`docs/EVALUATION.md`](EVALUATION.md)
- Architecture: [`docs/ARCHITECTURE.md`](ARCHITECTURE.md)
