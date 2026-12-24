# Study Copilot

A multi-agent exam-prep app built for the Zyrelyx Global AI Hackathon. Upload PDFs, ask grounded questions, take verified quizzes, and get a study plan that explains why it changed. Every answer, quiz question, and grade passes through a Verifier that checks cited verbatim quotes against cited pages before anything is shown or saved.

## Architecture

```mermaid
graph TD
    UI["Static three-panel UI (HTML/CSS/JS)"] --> API["FastAPI API and workspace cookie"]
    API --> ORCH["Orchestrator / Services"]
    ORCH --> RET["Retrieval agent (SQLite FTS5 BM25)"]
    ORCH --> QZ["Quiz agent (draft, repair, grade)"]
    ORCH --> VER["Verifier agent (verbatim quote + LLM judge)"]
    ORCH --> PLN["Planner agent (deterministic schedule + diff)"]
    RET --> DB[("SQLite WAL + FTS5 + trace_events")]
    QZ --> LLM["LLM gateway: Groq / Gemini / Fake"]
    VER --> LLM
    QZ --> DB
    VER --> DB
    PLN --> DB
    DB --> SEED["Shared read-only demo course seed"]

    classDef Primary fill:#00ffff,color:#000,stroke:#080d1a
    classDef Gateway fill:#ee82ff,color:#fff,stroke:#080d1a
    classDef DataLayer fill:#ff1493,color:#fff,stroke:#080d1a
    classDef External fill:#444,color:#ccc,stroke:#666

    class ORCH,RET,QZ,VER,PLN Primary
    class API,LLM Gateway
    class DB,SEED DataLayer
    class UI External

    legend Note over UI,SEED: Primary = agents | Gateway = API/LLM | DataLayer = SQLite/seed | External = browser
```

## Agents

| Agent | Responsibility |
|---|---|
| **Retrieval** | FTS5 BM25 keyword search over page-aware chunks, LIKE fallback, course isolation, wraps excerpts as untrusted source data. No embeddings API dependency. |
| **Quiz** | Drafts grounded questions with rubrics and citations, repairs a single rejected question/grade, grades answers via structured JSON output. |
| **Verifier** | Deterministic normalized verbatim-quote-on-page check first (no LLM call when it fails), then fresh-context LLM judge. Enforces rubric arithmetic. One repair attempt max (`VERIFY_MAX_ATTEMPTS=2`): failed answers are withheld, failed questions dropped, failed grades are never saved and the plan is unchanged. |
| **Planner** | Pure deterministic Python: mastery-weighted largest-remainder minute allocation over up to 14 days, deterministic diff and "why it changed" explanation, transactional replan. |
| **Orchestrator** | Workspace cookie, demo seed restore, rate limits, run/trace persistence, quota and error mapping, demo-result cache. |

## Local run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # set GROQ_API_KEY (or GEMINI_API_KEY + LLM_PROVIDER=gemini)
.venv/bin/python scripts/build_demo_course.py
env -u PYTHONPATH .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`. Health check: `GET /health` or `GET /healthz`.

> Unset `PYTHONPATH` when testing locally: inherited ROS2 Jazzy paths load `launch_testing` pytest plugins that require `yaml`.

## Environment variables

See `.env.example`. Key values: `LLM_PROVIDER` (`groq` default, `gemini`, or `fake`), `GROQ_API_KEY`, `GROQ_MODEL` (`openai/gpt-oss-120b`), `GEMINI_API_KEY`, `VERIFY_MAX_ATTEMPTS=2`, `DEMO_DAYS_UNTIL_EXAM=10`, `COOKIE_SECURE=false`, `TRUST_PROXY=true`.

## Third-party libraries and models

| Dependency | Version | Role |
|---|---|---|
| fastapi | 0.168.4 | HTTP API and static assets |
| uvicorn | 0.58.0 | ASGI server |
| httpx | 0.29.0 | Direct REST calls to LLM providers |
| pydantic | 2.14.4 | Validated structured outputs |
| pypdf | 7.4.2 | PDF text extraction |
| python-multipart | 0.0.37 | Multipart PDF uploads |
| reportlab | latest | Demo course PDF generation (dev/build only) |
| pytest / ruff | dev | Tests and linting |

**Models (remote API, no local weights):**
- Groq default: `openai/gpt-oss-120b` (supports `strict: true` structured outputs).
- Gemini alternative: `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite`.
- `fake` provider for offline deterministic tests.

## Groq FREE tier limits and demo budget

From the official [Groq rate-limits page](https://console.groq.com/docs/rate-limits), FREE plan for `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, and `qwen/qwen3.8-27b`:

- **10 RPM**, **100 RPD**, **8K TPM**, **200K TPD**.

One uncached full demo flow (ask, 4-question quiz, 2 graded answers, integrity probe) uses roughly **7 LLM requests** and **~12,000–14,000 tokens** with compact prompts and six FTS5 keyword chunks.

| Constraint | Limit | Full demo runs/day |
|---|---|---|
| Requests | 100 RPD / 7 | **~14** |
| Tokens | 200,000 TPD / ~13,000 | **~15** |
| Per-minute request | 10 RPM / 7 | ~1.4 runs/min |
| Per-minute tokens | 8,000 TPM / ~13,000 | ~0.6 runs/min |

So the **binding constraint is ~12–14 full uncached demo runs per day**, with occasional verifier repairs reducing it slightly. Results for the demo course are cached per workspace, so repeated demo runs after the first consume **zero** LLM requests. When the quota runs out, the app shows a clear message (`QUOTA_EXCEEDED`, HTTP 429 with `Retry-After`) and cached demo answers remain available.

Groq Services Agreement highlights: Cloud Services are governed by the Groq Services Agreement (not the website Terms of Use); Inputs/Outputs are Customer Data, Groq does not train on them unless explicitly permitted, and a zero-data-retention setting is available in the Console; free-tier/Beta services have no warranty and may be changed or discontinued.

## Privacy and safety

- PDF text is treated as **untrusted data**; system prompts forbid following instructions inside source excerpts.
- `wrap_source` strips literal `</source` markers and escapes angle brackets before wrapping excerpts.
- Uploads are capped at 10 MB / 40 pages with magic-byte, encryption, scanned-page, and page-count checks.
- Anonymous workspace via random HttpOnly cookie; no account or login required.
- SQLite WAL + `busy_timeout` + short transactions for concurrent runs.

## Testing

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/python scripts/build_demo_course.py
```

## License and originality

All application code, prompts, and the four CS 210 demo lectures are original work written for this project. Demo material is released under the [MIT License](LICENSE).
