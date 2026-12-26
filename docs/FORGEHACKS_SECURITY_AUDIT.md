# ForgeHacks December 2026 — Security & Hardening Audit

**Audited:** 2026-12-26  
**Scope:** FastAPI app (`app/main.py`, `app/services.py`, `app/db.py`), PDF handling (`app/pdfutil.py`), export (`app/export.py`), LLM providers (`app/llm/*.py`), and frontend rendering (`app/static/app.js`).  
**Method:** Manual code review plus targeted regression tests. This was a bounded pre-submission hardening pass, **not** a third-party penetration test.

## Summary

No critical or high-severity issues were found in the reviewed code. Three small hardening fixes were made during this pass and covered by regression tests; remaining risks are documented below as honest limitations.

## Controls Verified

| Area | Control | Where / Evidence |
|---|---|---|
| **Upload validation** | `%PDF` magic-byte check, max size (default 50 MB), max pages (100), max 5 docs per course, encrypted PDF rejection, scanned/no-text PDF rejection, unreadable PDF mapped to bounded 400 errors | `app/pdfutil.py`, `Service.upload`, `tests/test_api.py`, `tests/test_hardening.py` |
| **File handling / path traversal** | Upload bytes are stored at `DATA_DIR/uploads/<doc_id>.pdf` where `doc_id` is server-generated hex (`doc_` + `secrets.token_hex(8)`). The client filename is never used as a filesystem path; it is stored only as text and rendered via `textContent`. Demo bundle paths come from the checked-in seed manifest. | `Service.upload` (lines ~2062–2066), `app/pdfutil.py` |
| **Input validation** | Question length (500), answer length (2000), submission key length (128), integer question/course IDs, course title required, count clamped in the quiz service. Limits come from the active `Settings` object. | `app/main.py`, `tests/test_api.py`, `tests/test_hardening.py` |
| **JSON body handling (fixed)** | Malformed JSON or non-object JSON on `/api/ask`, `/api/quiz`, `/api/grade`, `/api/plan`, `/api/courses`, `/api/courses/select` now returns HTTP 400 with `BAD_JSON` instead of falling through to an unhandled 500. | `app/main.py` `_json_body`, `test_malformed_or_non_object_json_bodies_return_400` |
| **XSS / DOM safety** | Frontend builds DOM with `document.createElement` and `textContent`; no `innerHTML` in `app/static/app.js` (asserted by `tests/test_ui.py`). Strict CSP on the app (`default-src 'self'`, `script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`, no `unsafe-inline`); `/docs` and `/redoc` use a separate CDN-compatible CSP. | `app/main.py` `SECURITY_HEADERS`, `tests/test_hardening.py` |
| **Security headers** | CSP, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy` on normal responses and error responses. | `security_middleware`, `test_security_headers_on_index_assets_and_errors` |
| **Origin / CSRF protections** | Browser `Origin` header on mutating methods must match same origin (including proxied `X-Forwarded-Host`/`X-Forwarded-Proto` when `TRUST_PROXY=true`) or a configured `ALLOWED_ORIGINS` entry; `null` and cross-site origins get 403 `BAD_ORIGIN`. Session cookie is `HttpOnly`, `SameSite=Lax`, and `Secure` on HTTPS / `COOKIE_SECURE=true`. | `_origin_allowed`, `attach_workspace_cookie`, `test_origin_check_blocks_cross_origin_mutations` |
| **Error disclosure** | `AppError` responses carry controlled codes/messages. Unexpected exceptions return `{"code": "INTERNAL", "message": "An internal error occurred."}`; internal paths/keys are not echoed to clients (asserted in rollback/finalization tests). `/health` exposes only a sanitized build identifier. | `app_error_handler`, `_run_execute`, `test_grade_replan_failure_rolls_back_and_retry_is_idempotent`, `test_health_reports_safe_build_identifier` |
| **Timeouts & LLM limits** | Per-call LLM timeout, bounded retries/backoff, max output tokens, max verify attempts (2), wall-clock run deadline (`RUN_DEADLINE_S=120`) with fail-closed `RUN_DEADLINE` 504 and persisted failed run. Async and sync paths both enforce the deadline. | `app/llm/groq.py`, `app/llm/gemini.py`, `Service._run_execute`, `test_run_deadline_fails_closed_and_is_recorded` |
| **Provider key handling** | Groq sends the key as a bearer header. Gemini (fixed) now sends `x-goog-api-key` as a request header instead of a URL query parameter, so keys do not appear in URLs that could surface in logs/tracebacks. | `app/llm/gemini.py`, `test_gemini_api_key_is_sent_in_header_not_url` |
| **Rate limits** | Per-workspace (8/min) and per-IP (20/min) run limits, per-IP upload limit (3/10 min), configurable via `RATE_*` settings, returning 429 with `Retry-After`. | `Service.check_rate`, `tests/test_hardening.py` |
| **SQLite integrity** | Parameterized SQL throughout (no string-built user SQL). WAL-mode SQLite, `foreign_keys=ON`, `busy_timeout=5000`, `BEGIN IMMEDIATE` for writes, additive migrations. Grade persistence (answer + mastery + plan version/change + idempotency record) is one transaction; failures roll back completely. | `app/db.py`, `Service.grade`, `test_grade_replan_failure_rolls_back_and_retry_is_idempotent` |
| **Idempotent grading** | `submission_id` / `Idempotency-Key` (≤128 chars) replay returns the stored verified result with no new LLM call and no mastery/plan change; partial unique index backs uniqueness at the DB level. Rejected grades are never saved and can be retried. | `Service.grade`, `answers_submission_key_idx`, `test_rejected_grade_does_not_mutate_mastery_plan_or_answers`, `test_accepted_grade_with_different_submission_key_adds_new_attempt` |
| **Workspace isolation** | State, runs, source pages, export, quiz question IDs, and grading all filter by the workspace ID derived from the cookie token (128-bit random). Source pages and runs require ownership; grading checks the question belongs to a course owned by the workspace. | `Service.page_text`, `Service.get_run`, `Service.grade`, `test_quiz_is_workspace_scoped_and_not_stale_for_focus_weak`, evaluation scenario `workspace_isolation` |
| **PDF export** | Study-guide PDF is built from stored verified data with reportlab; text is HTML-escaped before `Paragraph`, and the download filename is slug-sanitized (`[a-z0-9-]`). | `app/export.py`, `Service.study_guide_pdf` |
| **Secrets hygiene** | `.env` is gitignored and untracked; repository contains no API keys. `render.yaml` marks `GROQ_API_KEY` as `sync: false`. | `.gitignore`, `render.yaml` |

## Fixes Applied This Pass

1. **Malformed JSON now returns 400 (`BAD_JSON`)** for all JSON endpoints instead of an unhandled 500. Covered by `test_malformed_or_non_object_json_bodies_return_400` (12 requests, asserts no run created).
2. **Active-settings limits and proxy flag**: `/api/ask`, `/api/grade`, `/api/upload`, client-IP detection, and cookie-secure detection now read the active service settings (`request.app.state.service.settings`) instead of the module-level default object. Production behavior is identical; tests and embedded configurations behave consistently. Question/answer limits are covered by `test_question_and_answer_length_limits_follow_active_settings`; the upload ceiling is covered by `test_default_upload_limit_allows_pdfs_larger_than_10mb`; the client-IP/cookie-secure lookups use the same helper and are behavior-identical under production settings.
3. **Gemini API key moved from URL query string to `x-goog-api-key` header** for both `generateContent` and `batchEmbedContents`. Covered by `test_gemini_api_key_is_sent_in_header_not_url`.

## Honest Limitations (Not Fixed)

These are known properties of a single-node hackathon demo; they are documented rather than hidden:

- **No user accounts or authentication.** Ownership is a random workspace cookie (`HttpOnly`, `SameSite=Lax`, 128-bit token). Anyone with the cookie can access that workspace; clearing cookies creates a new empty workspace. This is suitable for a demo, not for storing sensitive student data.
- **Rate limits are in-memory and per-process.** They reset on restart and are not shared across multiple instances or workers. They are a cheap abuse brake, not a DDoS defense; deploy behind a platform or reverse proxy with its own rate limiting for public traffic.
- **`TRUST_PROXY` defaults to `true`** (needed on Render). It trusts the first value of `X-Forwarded-For` / `X-Forwarded-Host` / `X-Forwarded-Proto`. If the app is exposed directly without a proxy that overwrites those headers, a client can spoof its IP for rate limiting or spoof the expected origin. Set `TRUST_PROXY=false` when not behind a trusted proxy.
- **Origin check allows requests without an `Origin` header** (non-browser clients such as curl). CSRF protection for browsers relies on the presence of `Origin` on cross-site mutating requests plus `SameSite=Lax` cookies; there are no per-request CSRF tokens.
- **No malware/content scanning of PDFs** beyond magic bytes, size, page, encryption, and text-extraction checks. The PDF parser runs in-process, so a crafted PDF can still consume CPU/memory up to the configured limits (50 MB, 100 pages, 3 uploads per 10 minutes per IP). There is no sandboxed parser or antivirus.
- **SQLite is single-node** with WAL and `busy_timeout`. Concurrent writes serialize; on ephemeral Render disks data resets on redeploy/restart. There is no backup or migration versioning beyond additive `ALTER TABLE` checks.
- **The demo LLM cache is shared across workspaces only for the read-only demo course**, keyed by course signature; user-uploaded courses are never cached. Cached responses are labeled `cached: true` in the UI/trace.
- **`/docs` and `/redoc` are publicly exposed** with a relaxed CSP (`'unsafe-inline'` + jsDelivr for Swagger/ReDoc). They are documentation-only and serve no user data, but can be disabled or restricted at the proxy for a minimal production surface.
- **Server-side logs may contain request metadata** (uvicorn access logs, exception log lines for internal errors). Provider exception chaining is server-side only and is not returned to clients; ensure log retention/access is appropriate if deploying publicly.
- **No independent security review, penetration test, or dependency audit was performed** for this submission beyond `ruff` and the 101-test suite. No production-grade security claim is made.
- **Browser verification was done with headless Chromium only** (desktop 1440×900 and mobile 390×844); Firefox/Safari were not exercised.

## Regression Coverage

The fixes above are covered by `tests/test_hardening.py` and `tests/test_core.py`; the full suite is **101 passing** (see [FORGEHACKS_TEST_REPORT.md](FORGEHACKS_TEST_REPORT.md)).
