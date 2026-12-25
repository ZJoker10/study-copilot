"""Operational hardening tests: headers, Origin checks, run deadline, cache bounds."""

import json
import time

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.contracts import (
    BatchJudgeItem,
    BatchJudgeVerdict,
    Citation,
    GradeDraft,
    GroundedAnswer,
    JudgeVerdict,
    QuestionBatch,
    QuestionDraft,
    QuestionRepair,
    RubricCriterion,
    RubricResult,
)
from app.llm.fake import FakeLLMProvider
from app.main import app
from app.services import AppError, Service

GOOD = Citation(
    doc_id="doc_demo_graphs",
    page=4,
    quote="Dijkstra's algorithm requires all edge weights to be non-negative.",
)
RUBRIC = [RubricCriterion(criterion="States the non-negative weight condition", points=3)]
QUESTION = QuestionDraft(
    topic="Graphs and Shortest Paths",
    prompt="What edge weights does Dijkstra's algorithm require?",
    expected_answer="All edge weights must be non-negative.",
    rubric=RUBRIC,
    citations=[GOOD],
)
QUESTION2 = QuestionDraft(
    topic="Graphs and Shortest Paths",
    prompt="Which algorithm handles negative edge weights?",
    expected_answer="Bellman-Ford.",
    rubric=RUBRIC,
    citations=[GOOD],
)
DRAFTS = {"questions": [QUESTION.model_dump(), QUESTION2.model_dump()]}
JUDGE_BATCH = BatchJudgeVerdict(
    verdicts=[
        BatchJudgeItem(index=0, verdict="supported", issues=[]),
        BatchJudgeItem(index=1, verdict="supported", issues=[]),
    ]
)
GRADE = GradeDraft(
    rubric_results=[RubricResult(criterion_index=0, points=3, explanation="Correct")],
    awarded_points=3,
    feedback="Correct.",
    missing_points=[],
    citations=[GOOD],
)
SUPPORTED = GroundedAnswer(
    answerable=True,
    answer="Dijkstra's algorithm requires all edge weights to be non-negative.",
    citations=[GOOD],
)


def _client(tmp_path, llm: FakeLLMProvider | None = None, **overrides) -> TestClient:
    settings = Settings(
        DATA_DIR=tmp_path / "data",
        SEED_DIR=Settings().SEED_DIR,
        LLM_PROVIDER="fake",
        RATE_RUNS_PER_MIN_WORKSPACE=1000,
        RATE_RUNS_PER_MIN_IP=1000,
        RATE_UPLOADS_PER_10MIN_IP=1000,
    ).override(**overrides)
    app.state.service = Service(settings, llm=llm or FakeLLMProvider())
    return TestClient(app)


def _activate_demo(client: TestClient) -> int:
    res = client.post("/api/courses/demo")
    assert res.status_code == 200, res.text
    return res.json()["course_id"]


def test_security_headers_on_index_assets_and_errors(tmp_path):
    client = _client(tmp_path)
    for path in ("/", "/health", "/static/app.js", "/static/app.css"):
        res = client.get(path)
        assert res.status_code == 200, path
        for header in (
            "Content-Security-Policy",
            "X-Content-Type-Options",
            "X-Frame-Options",
            "Referrer-Policy",
            "Permissions-Policy",
        ):
            assert header in res.headers, (path, header)

    index = client.get("/")
    csp = index.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "https://fonts.googleapis.com" in csp
    assert "https://fonts.gstatic.com" in csp
    assert "unsafe-inline" not in csp
    assert index.headers["X-Content-Type-Options"] == "nosniff"
    assert index.headers["X-Frame-Options"] == "DENY"

    missing = client.get("/api/sources/doc_demo_graphs/pages/4")
    assert missing.status_code == 404
    assert missing.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in missing.headers["Content-Security-Policy"]

    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "cdn.jsdelivr.net" in docs.headers["Content-Security-Policy"]


def test_origin_check_blocks_cross_origin_mutations(tmp_path):
    client = _client(tmp_path)
    blocked = client.post("/api/courses/demo", headers={"Origin": "https://evil.example"})
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "BAD_ORIGIN"
    assert "set-cookie" not in blocked.headers
    assert client.get("/api/state").json()["empty"] is True

    null_origin = client.post("/api/courses/demo", headers={"Origin": "null"})
    assert null_origin.status_code == 403

    same_origin = client.post("/api/courses/demo", headers={"Origin": "http://testserver"})
    assert same_origin.status_code == 200
    assert client.get("/api/state").json()["empty"] is False

    reset_blocked = client.post("/api/reset", headers={"Origin": "https://evil.example"})
    assert reset_blocked.status_code == 403
    assert client.get("/api/state").json()["empty"] is False

    # Same-host request behind a TLS-terminating reverse proxy.
    proxied = client.post(
        "/api/reset",
        headers={
            "Origin": "https://study-copilot-xd5s.onrender.com",
            "Host": "study-copilot-xd5s.onrender.com",
            "X-Forwarded-Host": "study-copilot-xd5s.onrender.com",
            "X-Forwarded-Proto": "https",
        },
    )
    assert proxied.status_code == 200, proxied.text
    assert client.get("/api/state").json()["empty"] is True

    # GET is not a mutating request; browser CORS still blocks reading responses.
    assert client.get(
        "/api/state", headers={"Origin": "https://evil.example"}
    ).status_code == 200

    client2 = _client(tmp_path / "extra", ALLOWED_ORIGINS="https://partner.example")
    allowed = client2.post(
        "/api/courses/demo", headers={"Origin": "https://partner.example"}
    )
    assert allowed.status_code == 200, allowed.text


def test_run_deadline_fails_closed_and_is_recorded(tmp_path):
    client = _client(tmp_path, RUN_DEADLINE_S=0.0)
    assert client.get("/api/state").status_code == 200
    _activate_demo(client)

    res = client.post("/api/probe")
    assert res.status_code == 504, res.text
    assert res.json()["error"]["code"] == "RUN_DEADLINE"
    latest = client.get("/api/runs/latest").json()["run"]
    assert latest is not None
    assert latest["status"] == "failed"
    assert latest["error_code"] == "RUN_DEADLINE"
    assert [event["kind"] for event in latest["events"]] == [
        "run_started",
        "run_finished",
    ]
    assert latest["events"][0]["details"]["deadline_s"] == 0.0
    finished = latest["events"][-1]
    assert finished["details"]["error_code"] == "RUN_DEADLINE"
    assert finished["details"]["status"] == "failed"

    started = client.post("/api/probe?async=1")
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "running"
    run_id = started.json()["run_id"]
    deadline = time.monotonic() + 5.0
    run: dict = {"status": "running"}
    while time.monotonic() < deadline:
        run = client.get(f"/api/runs/{run_id}").json()
        if run["status"] != "running":
            break
        time.sleep(0.01)
    assert run["status"] == "failed", run
    assert run["error_code"] == "RUN_DEADLINE"
    assert [event["kind"] for event in run["events"]] == ["run_started", "run_finished"]

    # The failed probe was never cached.
    assert client.app.state.service._demo_cache == {}

    normal_llm = FakeLLMProvider(
        generation_items=[
            JudgeVerdict(verdict="unsupported", issues=["Claim contradicts the quote."])
        ]
    )
    normal = _client(tmp_path / "normal", normal_llm, RUN_DEADLINE_S=5.0)
    assert normal.get("/api/state").status_code == 200
    _activate_demo(normal)
    ok = normal.post("/api/probe")
    assert ok.status_code == 200, ok.text
    run = normal.get("/api/runs/latest").json()["run"]
    assert run["status"] == "succeeded"
    assert run["events"][0]["details"]["deadline_s"] == 5.0


def test_demo_cache_is_bounded_and_lru(tmp_path):
    llm = FakeLLMProvider()
    client = _client(tmp_path, llm, DEMO_CACHE_MAX_ENTRIES=2)
    assert client.get("/api/state").status_code == 200
    _activate_demo(client)
    questions = [
        "What weights does Dijkstra need?",
        "How does quicksort partition?",
        "How does an AVL tree rotate?",
    ]
    for _ in questions:
        llm.add_item(SUPPORTED)
        llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    for question in questions:
        res = client.post("/api/ask", json={"question": question})
        assert res.status_code == 200, res.text
        assert res.json()["cached"] is False
    assert len(llm._calls) == 6
    service = client.app.state.service
    assert len(service._demo_cache) == 2

    # Touch the newest entry, then miss on the evicted oldest one.
    q3 = client.post("/api/ask", json={"question": questions[2]})
    assert q3.status_code == 200 and q3.json()["cached"] is True
    assert len(llm._calls) == 6

    llm.add_item(SUPPORTED)
    llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    q1 = client.post("/api/ask", json={"question": questions[0]})
    assert q1.status_code == 200 and q1.json()["cached"] is False
    assert len(llm._calls) == 8
    assert len(service._demo_cache) == 2

    # The touched q3 stayed cached; the untouched q2 was the eviction victim.
    q3_again = client.post("/api/ask", json={"question": questions[2]})
    assert q3_again.status_code == 200 and q3_again.json()["cached"] is True
    assert len(llm._calls) == 8


def test_grade_verification_details_are_returned_traced_and_persisted(tmp_path):
    llm = FakeLLMProvider(
        generation_items=[
            DRAFTS,
            JUDGE_BATCH,
            GRADE,
            JudgeVerdict(verdict="supported", issues=[]),
        ]
    )
    client = _client(tmp_path, llm)
    assert client.get("/api/state").status_code == 200
    _activate_demo(client)
    quiz = client.post("/api/quiz", json={"count": 2})
    assert quiz.status_code == 200, quiz.text
    qid = quiz.json()["questions"][0]["id"]

    res = client.post(
        "/api/grade",
        json={"question_id": qid, "answer": "All edge weights must be non-negative."},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["saved"] is True
    verification = data["verification"]
    assert verification["attempts"] == 1
    assert verification["judge_called"] is True
    assert verification["verdict"] == "supported"
    assert verification["issues"] == []
    assert verification["judge_issues"] == []
    assert verification["rubric_checks"] == [
        {
            "criterion_index": 0,
            "criterion": "States the non-negative weight condition",
            "points": 3,
            "max_points": 3,
            "explanation": "Correct",
            "in_range": True,
            "duplicate": False,
        }
    ]
    assert verification["arithmetic"] == {
        "awarded_points": 3,
        "rubric_sum": 3,
        "rubric_max": 3,
        "arithmetic_matches": True,
    }

    run = client.get(f"/api/runs/{data['run_id']}").json()
    verify_events = [event for event in run["events"] if event["action"] == "verify_grade"]
    assert len(verify_events) == 1
    details = verify_events[0]["details"]
    assert details["rubric_checks"] == verification["rubric_checks"]
    assert details["arithmetic"] == verification["arithmetic"]
    assert details["judge_issues"] == []
    assert details["judge_called"] is True

    conn = client.app.state.service.db.connect()
    try:
        row = conn.execute("SELECT verification_json FROM answers").fetchone()
    finally:
        conn.close()
    assert row is not None
    assert json.loads(row["verification_json"]) == verification


def test_judge_rejected_grade_exposes_judge_issues_without_saving(tmp_path):
    judge_issues = ["Judge says the feedback is unsupported."]
    rejected = JudgeVerdict(verdict="unsupported", issues=judge_issues)
    llm = FakeLLMProvider(
        generation_items=[
            DRAFTS,
            JUDGE_BATCH,
            GRADE,
            rejected,
            GRADE,
            rejected,
        ]
    )
    client = _client(tmp_path, llm)
    assert client.get("/api/state").status_code == 200
    _activate_demo(client)
    quiz = client.post("/api/quiz", json={"count": 2})
    assert quiz.status_code == 200, quiz.text
    qid = quiz.json()["questions"][0]["id"]
    before = client.get("/api/state").json()["plan"]["version"]

    res = client.post(
        "/api/grade",
        json={"question_id": qid, "answer": "All edge weights must be non-negative."},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["saved"] is False
    assert data["withheld"] is True
    assert data["issues"] == judge_issues
    verification = data["verification"]
    assert verification["attempts"] == 2
    assert verification["judge_called"] is True
    assert verification["verdict"] == "unsupported"
    assert verification["judge_issues"] == judge_issues
    assert verification["arithmetic"]["arithmetic_matches"] is True

    assert client.get("/api/state").json()["plan"]["version"] == before
    conn = client.app.state.service.db.connect()
    try:
        answers = conn.execute("SELECT COUNT(*) AS n FROM answers").fetchone()["n"]
    finally:
        conn.close()
    assert answers == 0

    run = client.get(f"/api/runs/{data['run_id']}").json()
    verify_events = [event for event in run["events"] if event["action"] == "verify_grade"]
    assert [event["attempt"] for event in verify_events] == [1, 2]
    assert all(event["details"]["judge_issues"] == judge_issues for event in verify_events)
    assert any(event["action"] == "withhold_grade" for event in run["events"])


def test_quiz_is_workspace_scoped_and_not_stale_for_focus_weak(tmp_path):
    """Quizzes must never reuse another workspace's question IDs or stale mastery."""
    batch = QuestionBatch(questions=[QUESTION, QUESTION2])
    verdict = BatchJudgeVerdict(
        verdicts=[
            BatchJudgeItem(index=0, verdict="supported", issues=[]),
            BatchJudgeItem(index=1, verdict="supported", issues=[]),
        ]
    )
    llm = FakeLLMProvider(
        generation_items=[
            batch, verdict,  # workspace A quiz
            batch, verdict,  # workspace B quiz
            GRADE, JudgeVerdict(verdict="supported", issues=[]),  # grade A
            batch, verdict,  # A focus_weak after mastery changed
        ]
    )
    settings = Settings(
        DATA_DIR=tmp_path / "data",
        SEED_DIR=Settings().SEED_DIR,
        LLM_PROVIDER="fake",
        RATE_RUNS_PER_MIN_WORKSPACE=1000,
        RATE_RUNS_PER_MIN_IP=1000,
        RATE_UPLOADS_PER_10MIN_IP=1000,
    )
    svc = Service(settings, llm=llm)
    ws_a, _, _ = svc.get_or_create_workspace(None)
    ws_b, _, _ = svc.get_or_create_workspace(None)
    svc.activate_demo(ws_a)
    svc.activate_demo(ws_b)

    quiz_a = svc.quiz(ws_a, count=2)
    quiz_b = svc.quiz(ws_b, count=2)
    assert quiz_a["cached"] is False and quiz_b["cached"] is False
    assert quiz_a["quiz_id"] != quiz_b["quiz_id"]
    ids_a = {q["id"] for q in quiz_a["questions"]}
    ids_b = {q["id"] for q in quiz_b["questions"]}
    assert ids_a.isdisjoint(ids_b)

    # B's question IDs must not be gradeable from A, and A's must grade cleanly.
    calls_before_grade = len(llm._calls)
    with pytest.raises(AppError) as exc:
        svc.grade(ws_a, min(ids_b), "All edge weights must be non-negative.")
    assert exc.value.status_code == 404
    assert len(llm._calls) == calls_before_grade
    graded = svc.grade(ws_a, min(ids_a), "All edge weights must be non-negative.")
    assert graded["saved"] is True

    # focus_weak reflects new mastery instead of returning a cached quiz.
    conn = svc.db.connect()
    try:
        topic_id = conn.execute(
            "SELECT id FROM topics WHERE course_id = ? ORDER BY position LIMIT 1",
            (svc.default_course(ws_a),),
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO mastery (course_id, topic, attempts, points_earned, "
            "points_possible, updated_at) VALUES (?, ?, 1, 0, 10, ?)",
            (svc.default_course(ws_a), topic_id, svc.db.utcnow()),
        )
        conn.commit()
    finally:
        conn.close()
    calls_before_weak = len(llm._calls)
    weak_quiz = svc.quiz(ws_a, count=2, focus_weak=True)
    assert weak_quiz["cached"] is False
    assert len(llm._calls) - calls_before_weak == 2


def test_quiz_repairs_every_rejected_draft(tmp_path):
    """Each rejected quote gets one repair attempt, not just the first draft."""
    bad = Citation(doc_id="doc_demo_graphs", page=4, quote="Dijkstra needs positive weights.")
    bad_questions = [
        QUESTION.model_copy(update={"citations": [bad]}),
        QUESTION2.model_copy(update={"citations": [bad]}),
    ]
    llm = FakeLLMProvider(
        generation_items=[
            QuestionBatch(questions=bad_questions),
            QuestionRepair(question=QUESTION),
            JudgeVerdict(verdict="supported", issues=[]),
            QuestionRepair(question=QUESTION2),
            JudgeVerdict(verdict="supported", issues=[]),
        ]
    )
    svc = Service(
        Settings(
            DATA_DIR=tmp_path / "data",
            SEED_DIR=Settings().SEED_DIR,
            LLM_PROVIDER="fake",
            RATE_RUNS_PER_MIN_WORKSPACE=1000,
            RATE_RUNS_PER_MIN_IP=1000,
            RATE_UPLOADS_PER_10MIN_IP=1000,
        ),
        llm=llm,
    )
    ws, _, _ = svc.get_or_create_workspace(None)
    svc.activate_demo(ws)
    result = svc.quiz(ws, count=2)
    assert len(result["questions"]) == 2
    assert result["dropped"] == 2
    assert [c["purpose"] for c in llm._calls] == [
        "quiz_draft", "quiz_repair", "verify", "quiz_repair", "verify",
    ]
