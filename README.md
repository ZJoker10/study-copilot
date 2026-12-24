# Study Copilot

A multi-agent exam-prep app that answers questions from your PDFs only after verifying cited quotes, generates graded quizzes, and adapts your study plan to what you got wrong.

**[Try the live app → https://study-copilot-xd5s.onrender.com/](https://study-copilot-xd5s.onrender.com/)**

On Render's free tier the service spins down after inactivity, so the first load can take about a minute.

[![CI](https://github.com/ZJoker10/study-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/ZJoker10/study-copilot/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## The Verifier in action

The screenshot below shows a real Ask run on the live app: the first answer is **rejected** by the Verifier because a cited quote is not found verbatim on the cited page, the Retrieval step repairs it once, and the second check passes (`supported`). `AGENT_TRACE.EXE` shows each handoff and latency.

For a reliable rejection demo, use **Test the fact-checker** (`SYSTEM_SCAN.EXE`). It sends a **deliberately false claim** with a real quote through the same pipeline and shows `REJECTED` with the judge's issues. Do not rely on a natural rejection in Ask.

![Agent trace showing the Verifier rejecting an answer, repairing it, and marking the result supported](docs/verifier-reject-repair.png)

## The problem, and what is different

Uploading lecture PDFs to a generic chat assistant gives fluent answers with no guarantee that a claim is actually in the notes, and study schedules that never react to what you missed. Study Copilot adds two safeguards:

- **Verified citations.** Every answer, quiz question, and grade must include a `doc_id`, page number, and verbatim quote that exists on that page. The Verifier checks quotes deterministically before any LLM judge runs. When verification fails, answers are withheld, quiz questions are dropped, and grades are not saved. One repair attempt is allowed (`VERIFY_MAX_ATTEMPTS=2`).
- **A plan that adapts to your material and quiz mistakes.** Uploading a PDF derives topics from its headings (or one validated LLM topic call) and rebuilds the plan. Graded answers update topic mastery in SQLite, and the deterministic Planner writes a new plan version with a diff and a plain-English reason explaining which topics gained or lost minutes after the quiz or upload.

## Architecture

```mermaid
graph TD
    UI["Static three-panel UI (HTML/CSS/JS)"] --> API["FastAPI app/main.py"]
    API --> ORCH["Orchestrator: app/services.py"]
    ORCH --> RET["Retrieval agent"]
    ORCH --> QZ["Quiz agent"]
    ORCH --> VER["Verifier agent"]
    ORCH --> PLN["Planner agent"]
    RET --> DB[("SQLite WAL + FTS5 index")]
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

    subgraph Legend["Legend"]
        direction LR
        L1["Primary = agents"]:::Primary
        L2["Gateway = API / LLM"]:::Gateway
        L3["DataLayer = SQLite / seed"]:::DataLayer
        L4["External = browser"]:::External
    end

    class ORCH,RET,QZ,VER,PLN Primary
    class API,LLM Gateway
    class DB,SEED DataLayer
    class UI External
    style Legend fill:#080d1a,color:#00ffff,stroke:#00ffff
```

| Agent | What it does |
|---|---|
| **Retrieval** (`app/agents/retrieval.py`) | FTS5 BM25 keyword search over page-aware chunks with a LIKE fallback, course isolation, and untrusted-source wrapping. No embeddings API. |
| **Quiz** (`app/agents/quiz.py`) | Drafts and repairs grounded quiz questions with rubrics and citations; grades and repairs student answers using Pydantic-validated JSON output. |
| **Verifier** (`app/agents/verifier.py`) | Normalized verbatim quote-on-page check and rubric arithmetic first, then a fresh-context LLM judge. Skips the LLM when deterministic checks fail. |
| **Planner** (`app/agents/planner.py`) | Pure Python mastery-weighted, largest-remainder allocation over up to 14 days, deterministic plan diff, "why it changed" text, and transactional replan. |
| **Orchestrator** (`app/services.py`) | Anonymous workspace cookie, active course selection, demo seed restore, PDF uploads with derived topics, run and trace persistence, rate limits, document-signature-aware demo cache, and friendly quota/error mapping. |

## Try it in 2 minutes

1. Open the [live app](https://study-copilot-xd5s.onrender.com/). The preloaded **CS 210: Algorithms & Data Structures** demo course (four original lecture PDFs, exam date 10 days ahead) loads automatically in the Y2K cyber-retro UI (`SOURCES.EXE`, `WORKSPACE.EXE`, `AGENT_TRACE.EXE`).
2. In the **Ask** tab, click an example chip or enter `Why can't Dijkstra's algorithm handle negative edge weights?`, then click the citation to see the quoted passage in `SOURCE_PEEK.EXE`. Watch `AGENT_TRACE.EXE` for the handoffs and latencies.
3. Open the **Quiz** tab, generate a quiz, and submit an answer. A verified grade shows a **PASS** stamp, saves to the database, and creates a new plan version; a rejected grade shows **RETRY** and does not change the plan.
4. Open the **Plan** tab to see the day-by-day schedule, topic mastery bars, and the reason the plan changed after grading.
5. Open **Test the fact-checker** (`SYSTEM_SCAN.EXE`) to run a deliberately false claim citing a real sentence through the same pipeline; the fact-checker shows `REJECTED`. Use this probe for rejection demos instead of relying on a natural Ask rejection. Use **Reset demo** to restore the preloaded demo course, switch back to it, and clear the demo result cache; your own courses stay in the course selector.

### Use your own PDFs

Create a course in the left panel (or upload a PDF while the demo is active, which starts a separate course and leaves the demo untouched). Topics are derived from PDF headings, or with one validated LLM topic call per upload when no headings are found; the plan is rebuilt after each upload. Example question chips in the demo are the three CS 210 questions; for your own course they are built deterministically from that course's topics with no extra LLM calls, and stay hidden until the course has a PDF. Use the course selector to switch back to the demo or between your own courses. A new course with no PDFs shows an upload-first state, and answers are never served from cache after a course's documents change.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # set GROQ_API_KEY (or GEMINI_API_KEY with LLM_PROVIDER=gemini)
.venv/bin/python scripts/build_demo_course.py
env -u PYTHONPATH .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`; health check at `/healthz`. The app loads `.env` automatically at startup without overriding existing environment variables. Unset `PYTHONPATH` locally so inherited ROS2 Jazzy paths do not load `launch_testing` pytest plugins.

### Environment variables

See `.env.example` for the full list. Main ones: `LLM_PROVIDER` (`groq`, `gemini`, or `fake`), `GROQ_API_KEY`, `GROQ_MODEL` (`openai/gpt-oss-120b`), `GEMINI_API_KEY`, `VERIFY_MAX_ATTEMPTS=2`, `DEMO_DAYS_UNTIL_EXAM=10`, `COOKIE_SECURE=false`, `TRUST_PROXY=true`, `DATA_DIR`, `SEED_DIR`.

### Tests

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/python scripts/build_demo_course.py
```

CI (`.github/workflows/ci.yml`) runs `ruff check .` and `python -m pytest -q` on Python 3.12.

## Error handling and known limitations

- **Provider failures** (`LLMTimeout`, `LLMRateLimited`, `LLMUnavailable`, `LLMInvalidOutput`) retry with bounded exponential backoff and map to HTTP 504, 429 (with `Retry-After`), 503, and 502 with clear messages. When the free quota runs out, `QUOTA_EXCEEDED` is shown and cached demo results remain available.
- **Upload validation**: 10 MB and 100 page limits, `%PDF` magic bytes, encryption, page count, and a 50-character minimum of extractable text; at most 5 documents per course.
- **Groq free-tier limits**: for `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, and `qwen/qwen3.8-27b`, the [official rate-limits page](https://console.groq.com/docs/rate-limits) lists **10 RPM, 100 RPD, 8K TPM, 200K TPD**. An uncached full demo flow uses roughly 7 LLM requests and 13K tokens, so expect about **12–14 full demo runs per day**; repeated demo answers and quizzes are cached per workspace and keyed by the course's document signature so they do not call the LLM.
- **Render free tier uses ephemeral disk**: uploaded PDFs, workspace state, and the SQLite database are wiped on restart or redeploy. The preloaded demo course is restored from `seed/demo_course.json` at startup.
- **Keyword retrieval only**: FTS5 BM25 matches keywords; there is no semantic or embedding-based search.
- **Anonymous workspaces**: an HttpOnly cookie isolates each browser workspace, with per-workspace and per-IP rate limits. Do not upload confidential documents to the public deployment.

## Third-party libraries and models

| Dependency | Version | Role |
|---|---|---|
| fastapi | 0.168.4 | HTTP API and static assets |
| uvicorn | 0.58.0 | ASGI server |
| httpx | 0.29.0 | Direct REST calls to LLM providers |
| pydantic | 2.14.4 | Validated structured outputs |
| pypdf | 7.4.2 | PDF text extraction |
| python-multipart | 0.0.37 | Multipart PDF uploads |
| reportlab | unpinned | Demo course PDF generation (build script) |
| pytest, ruff | dev | Tests and linting |

**Models (remote APIs only, no local weights):** Groq `openai/gpt-oss-120b` by default (strict JSON schema outputs), Gemini `gemini-3.5-flash-lite` as an env-switchable alternative, and a `fake` provider for offline deterministic tests. No embeddings model or vector database is used.

All application code, prompts, and the four CS 210 demo lectures are original work, released under the [MIT License](LICENSE).
