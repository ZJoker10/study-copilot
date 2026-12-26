# ForgeHacks December 2026 — Deployment Verification

**Verified:** 2026-12-26 (Sat)  
**Scope:** Repository deployment configuration (`render.yaml`), the existing hosted Render service, and live smoke checks against the deployed build. No Render dashboard credentials were used and no Render settings were changed.

## Summary

- The repository was pushed normally to `origin/main` (`https://github.com/ZJoker10/study-copilot`); no history was rewritten and no tags were moved.
- **Render auto-deploy is enabled on the existing service.** Before the push, `https://study-copilot-xd5s.onrender.com/healthz` reported build `37d75f4` (the pre-ForgeHacks HEAD). Within about one minute of pushing commit `69b8990`, the same service reported build `69b8990ff5d727ed18857688a35618dcc6c1df33` (the ForgeHacks release commit) with HTTP 200. Because Render tracks `main`, later docs-only commits also trigger auto-deploy; they carry no application code changes, so `/healthz` may report the newer docs commit hash while serving the same app.
- The deployed build serves the EMBER/INFERNO UI (`<title>Study Copilot — Evidence-gated exam prep</title>`, **Evidence Gate probe** present, `SYSTEM_SCAN.EXE` absent, `#ff6b35` palette in `/static/app.css`, `/static/favicon.svg` returns `200 image/svg+xml`).
- A live smoke on the deployed service showed the real Groq provider working for an ask, quiz generation, fact-checker probe, and one verified grade — then the next grade failed with `QUOTA_EXCEEDED` (free-tier quota/rate limit). Live availability is real but **quota-limited**, which is why the deterministic demo server is recommended for the one-take recording (with disclosure).
- GitHub Actions CI on the release commit `69b8990` completed with **success** (https://github.com/ZJoker10/study-copilot/actions/runs/51965161893).
- Pushing to `main` replaced the previous Zyrelyx-live build on the existing service via Render auto-deploy. That was an automatic consequence of the requested normal push; no manual Render configuration or rollback was performed. If the old Zyrelyx demo URL must be preserved as-is, use the Render dashboard to roll back/restore that service or disable auto-deploy and use a separate service going forward.

## `render.yaml` Audit

Tracked `render.yaml` (unchanged by the ForgeHacks work):

| Key | Value | Notes |
|---|---|---|
| `type` | `web` | Web service |
| `name` | `study-copilot` | Blueprint service name; the live service hostname is `study-copilot-xd5s.onrender.com` |
| `runtime` | `python` | Python runtime |
| `region` | `frankfurt` | Region |
| `plan` | `free` | Free instance; ephemeral disk resets on restart/redeploy |
| `buildCommand` | `pip install -r requirements.txt` | No frontend build step |
| `startCommand` | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` | Standard ASGI start |
| `healthCheckPath` | `/healthz` | Matches the app route |
| `LLM_PROVIDER` | `groq` | Real provider; **do not** use `fake` on Render |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Primary model |
| `GROQ_FALLBACK_MODEL` | `openai/gpt-oss-20b` | Fallback on persistent 429/quota; observed live model in smoke checks |
| `GROQ_API_KEY` | `sync: false` | Secret must be set in Render dashboard; never commit it |
| `COOKIE_SECURE` | `"true"` | Secure workspace cookie |
| `TRUST_PROXY` | `"true"` | Trust Render proxy headers for client IP/origin/proto |

**Required environment variables:** `GROQ_API_KEY` (manual secret in Render), `LLM_PROVIDER=groq`, and the model/fallback settings above. Optional provider override: `LLM_PROVIDER=gemini` with `GEMINI_API_KEY`. Do **not** set `LLM_PROVIDER=fake` or run `scripts/dev_demo_server.py` on Render as a demo service: `FakeLLMProvider` with no queued responses returns errors, and the deterministic script is a local development helper only.

**Note on `render.yaml` blueprint application:** applying a blueprint with `name: study-copilot` may create a new service or conflict with the existing `study-copilot-xd5s` service. Do not apply the blueprint blindly on top of the existing service; inspect the Render dashboard first.

## Live Smoke Results (2026-12-26, deployed build `69b8990`)

All requests used an isolated fresh cookie jar (new workspace); no other workspaces or settings were touched. No API keys were read, printed, or exposed.

| Check | Endpoint / flow | Result |
|---|---|---|
| Health | `GET /healthz` | `200`, `{"status":"ok","version":"1.0.0","build":"69b8990ff5d727ed18857688a35618dcc6c1df33"}` |
| Deployed UI | `GET /`, `GET /static/app.css`, `GET /static/favicon.svg` | Title `Study Copilot — Evidence-gated exam prep`; `Evidence Gate probe` present; `SYSTEM_SCAN.EXE` absent; 6 `#ff6b35` occurrences and 0 `#FF47A3`; favicon `200 image/svg+xml` |
| Demo activation | `POST /api/courses/demo` | `{"course_id":1,"is_demo":true}` |
| Ask (live Groq) | `POST /api/ask?async=1` — "What is the time complexity of merge sort?" | `status=succeeded`, `cached=false`, model `openai/gpt-oss-20b`, ~2.1s, verified grounded answer |
| Quiz (live Groq) | `POST /api/quiz?async=1` (`count=2`) | `status=succeeded`, model `openai/gpt-oss-20b`, ~7.4s, 2 questions returned |
| Probe (live Groq) | `POST /api/probe?async=1` | `status=succeeded`, verdict `unsupported` (rejected) as designed, ~11.1s |
| Grade 1 (live Groq) | `POST /api/grade?async=1` for quiz question 1 with a correct answer | `status=succeeded`, `saved=true`, `awarded_points=5`, `max_points=5`, ~4.9s |
| Grade 2 (live Groq) | `POST /api/grade?async=1` for quiz question 2 with a deliberately wrong answer | `status=failed`, `error_code=QUOTA_EXCEEDED` after retries (~30s) — free-tier quota/rate limit reached; grade was not saved |

**Interpretation:** the hosted deployment is real, updated, and capable of live Groq calls, but free-tier quota can interrupt a multi-call workflow mid-demo. One live smoke run is not a reliability or accuracy benchmark; the 36/36 synthetic evaluation remains guardrail-only evidence.

## Local Live-Provider Check

A local smoke with `LLM_PROVIDER=groq` on 2026-12-26 returned a run that failed immediately with `LLM_UNAVAILABLE` (the local key/environment was not available or rejected). This does not contradict the hosted service working; it means the local environment is not set up for a live recording. Local `.env` contents were not read or printed.

## If Recording a Live-Provider Demo (Optional)

1. Use the deployed URL `https://study-copilot-xd5s.onrender.com/` or a local instance with a working `GROQ_API_KEY`.
2. Before recording, rehearse the full ask → quiz → grade ×2 → probe flow and confirm quota is available; live quiz questions will differ from the deterministic script, so answer whatever grounded questions appear (one correctly, one deliberately wrong).
3. If any call shows `QUOTA_EXCEEDED` or an error, stop and use the deterministic demo server (`scripts/dev_demo_server.py`) with the mandatory on-screen disclosure instead. Never edit or fake a result.
4. Do not claim live-model accuracy from a single demo run; free-tier latency and quota remain limitations.

## Manual Deployment Actions (Not Performed)

- [ ] (If desired) Open the Render dashboard and confirm the existing service settings match `render.yaml` and that `GROQ_API_KEY` is still configured.
- [ ] (If the old Zyrelyx live demo must be preserved) Roll back/restore the old service or create a separate Render service/branch for ForgeHacks; do not disturb the running ForgeHacks deployment unexpectedly.
- [ ] (If creating a separate service) Use a unique service name, connect the repository/branch, copy the env vars from the table above, set `GROQ_API_KEY` manually, and verify `/healthz` build matches the target commit before linking it in Devpost.
- [ ] Re-test the hosted demo flow after any Render setting change; ephemeral disk means courses/uploads reset on redeploy/restart.
