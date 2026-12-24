"""API and thin end-to-end workflow tests."""

from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.config import Settings
from app.contracts import (
    BatchJudgeItem,
    BatchJudgeVerdict,
    Citation,
    GradeDraft,
    GroundedAnswer,
    JudgeVerdict,
    QuestionDraft,
    RubricCriterion,
    RubricResult,
)
from app.llm.base import LLMRateLimited
from app.llm.fake import FakeLLMProvider
from app.main import app
from app.services import Service

GOOD = Citation(
    doc_id="doc_demo_graphs", page=4,
    quote="Dijkstra's algorithm requires all edge weights to be non-negative.",
)
RUBRIC = [RubricCriterion(criterion="States the non-negative weight condition", points=3)]
QUESTION = QuestionDraft(
    topic="Graphs and Shortest Paths",
    prompt="What edge weights does Dijkstra's algorithm require?",
    expected_answer="All edge weights must be non-negative.",
    rubric=RUBRIC, citations=[GOOD],
)
QUESTION2 = QuestionDraft(
    topic="Graphs and Shortest Paths",
    prompt="Which algorithm handles negative edge weights?",
    expected_answer="Bellman-Ford.",
    rubric=RUBRIC, citations=[GOOD],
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
    awarded_points=3, feedback="Good", missing_points=[], citations=[GOOD],
)


def _client(tmp_path, llm: FakeLLMProvider) -> TestClient:
    settings = Settings(
        DATA_DIR=tmp_path / "data",
        SEED_DIR=Settings().SEED_DIR,
        LLM_PROVIDER="fake",
        RATE_RUNS_PER_MIN_WORKSPACE=100,
        RATE_RUNS_PER_MIN_IP=100,
    )
    app.state.service = Service(settings, llm=llm)
    return TestClient(app)


def test_state_and_workspace_isolation(tmp_path):
    client = _client(tmp_path, FakeLLMProvider())
    r1 = client.get("/api/state")
    assert r1.status_code == 200
    state = r1.json()
    assert len(state["documents"]) == 4
    assert [d["title"].split(":")[0] for d in state["documents"]] == [
        "Lecture 1", "Lecture 2", "Lecture 3", "Lecture 4"
    ]
    assert state["plan"]["version"] == 1
    assert isinstance(state["mastery"], list)
    cookie = r1.cookies.get("study_copilot_ws")
    assert cookie
    # A different client with no cookie gets its own workspace
    r2 = TestClient(app).get("/api/state")
    assert r2.cookies.get("study_copilot_ws") != cookie


def test_thin_end_to_end_ask_quiz_grade_probe(tmp_path):
    llm = FakeLLMProvider(
        generation_items=[
            GroundedAnswer(answerable=True, answer="Non-negative weights.", citations=[GOOD]),
            JudgeVerdict(verdict="supported", issues=[]),
            DRAFTS,
            JUDGE_BATCH,
            GRADE,
            JudgeVerdict(verdict="supported", issues=[]),
            JudgeVerdict(verdict="unsupported", issues=["Claim contradicts the cited quote."]),
        ]
    )
    client = _client(tmp_path, llm)
    assert client.get("/api/state").status_code == 200

    ask = client.post("/api/ask", json={"question": "What weights does Dijkstra need?"})
    assert ask.status_code == 200, ask.text
    assert ask.json()["citations"][0]["doc_id"] == "doc_demo_graphs"
    ask_events = client.get(f"/api/runs/{ask.json()['run_id']}").json()["events"]
    assert len(ask_events) >= 3
    assert "Quiz" not in {e["agent"] for e in ask_events}
    assert all(e["agent"] in {"Orchestrator", "Retrieval", "Verifier"} for e in ask_events)

    q = client.post("/api/quiz", json={"count": 2})
    assert q.status_code == 200, q.text
    qid = q.json()["questions"][0]["id"]
    assert qid is not None

    grade = client.post("/api/grade", json={"question_id": qid, "answer": "Non-negative"})
    assert grade.status_code == 200, grade.text
    assert grade.json()["saved"] is True
    assert grade.json()["awarded_points"] == 3
    assert grade.json()["plan_version"] == 2
    assert grade.json()["reason_text"]

    probe = client.post("/api/probe")
    assert probe.status_code == 200, probe.text
    assert probe.json()["verdict"] == "unsupported"


def test_demo_cache_avoids_llm_calls(tmp_path):
    llm = FakeLLMProvider(
        generation_items=[
            GroundedAnswer(answerable=True, answer="Non-negative weights.", citations=[GOOD]),
            JudgeVerdict(verdict="supported", issues=[]),
        ]
    )
    client = _client(tmp_path, llm)
    client.get("/api/state")
    payload = {"question": "What weights does Dijkstra need?"}
    first = client.post("/api/ask", json=payload)
    second = client.post("/api/ask", json=payload)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json()["cached"] is False
    assert second.json()["cached"] is True
    assert len(llm._calls) == 2


def test_rejected_grade_does_not_change_plan(tmp_path):
    llm = FakeLLMProvider(
        generation_items=[
            DRAFTS,
            JUDGE_BATCH,
            GRADE.model_copy(update={"awarded_points": 5}),
            GRADE.model_copy(update={"awarded_points": 5}),
        ]
    )
    client = _client(tmp_path, llm)
    client.get("/api/state")
    qid = client.post("/api/quiz", json={"count": 2}).json()["questions"][0]["id"]
    before = client.get("/api/state").json()["plan"]["version"]
    result = client.post("/api/grade", json={"question_id": qid, "answer": "bad"})
    assert result.status_code == 200, result.text
    assert result.json()["saved"] is False
    assert client.get("/api/state").json()["plan"]["version"] == before


def test_quota_exhausted_clear_message(tmp_path):
    class QuotaLLM(FakeLLMProvider):
        def generate_structured(self, *args, **kwargs):
            raise LLMRateLimited(retry_after=5)

    client = _client(tmp_path, QuotaLLM())
    client.get("/api/state")
    resp = client.post("/api/ask", json={"question": "Dijkstra weights?"})
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "QUOTA_EXCEEDED"
    assert "quota" in resp.json()["error"]["message"].lower()
    assert resp.headers.get("Retry-After") == "5"


def test_end_to_end_upload_quiz_grade_plan_probe(tmp_path):
    """Upload, quiz, grade, plan update and verifier probe in one workspace flow."""
    llm = FakeLLMProvider(
        generation_items=[
            DRAFTS,
            JUDGE_BATCH,
            GRADE,
            JudgeVerdict(verdict="supported", issues=[]),
            JudgeVerdict(verdict="unsupported", issues=["Claim contradicts the cited quote."]),
        ]
    )
    client = _client(tmp_path, llm)
    client.get("/api/state")

    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 700, "This PDF has enough extractable text to pass the scanned document check.")
    c.showPage()
    c.save()
    up = client.post("/api/upload", files={"file": ("notes.pdf", buf.getvalue())})
    assert up.status_code == 200, up.text
    assert any(d["filename"] == "notes.pdf" for d in client.get("/api/state").json()["documents"])

    q = client.post("/api/quiz", json={"count": 2})
    assert q.status_code == 200, q.text
    qid = q.json()["questions"][0]["id"]
    quiz_events = client.get(f"/api/runs/{q.json()['run_id']}").json()["events"]
    assert {e["agent"] for e in quiz_events} >= {"Retrieval", "Quiz", "Verifier"}

    plan_before = client.get("/api/state").json()["plan"]["version"]
    grade = client.post("/api/grade", json={"question_id": qid, "answer": "Non-negative"})
    assert grade.status_code == 200, grade.text
    assert grade.json()["saved"] is True
    assert grade.json()["plan_version"] == plan_before + 1
    assert client.get("/api/state").json()["plan"]["version"] == plan_before + 1

    probe = client.post("/api/probe")
    assert probe.status_code == 200, probe.text
    assert probe.json()["verdict"] == "unsupported"


def test_upload_validation_and_reset(tmp_path):
    client = _client(tmp_path, FakeLLMProvider())
    client.get("/api/state")
    assert client.post("/api/upload", files={"file": ("bad.txt", b"not a pdf")}).status_code == 400
    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 700, "This PDF has sufficient extractable text to pass the scanned check.")
    c.showPage()
    c.save()
    ok = client.post("/api/upload", files={"file": ("notes.pdf", buf.getvalue())})
    assert ok.status_code == 200, ok.text
    assert ok.json()["page_count"] == 1
    assert len(client.get("/api/state").json()["documents"]) == 5
    assert client.post("/api/reset").json()["reset"] is True
    assert len(client.get("/api/state").json()["documents"]) == 4
