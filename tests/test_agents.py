"""Tests for Verifier, Quiz, and Planner agents."""

from datetime import date

from app.agents.planner import build_schedule, plan_diff, replan
from app.agents.quiz import draft_questions, grade_answer, repair_question
from app.agents.verifier import (
    check_citations,
    validate_grade,
    verify_answer,
    verify_grade,
    verify_probe,
    verify_questions_batch,
)
from app.contracts import (
    Citation,
    GradeDraft,
    GroundedAnswer,
    JudgeVerdict,
    QuestionDraft,
    RubricCriterion,
    RubricResult,
)
from app.llm.fake import FakeLLMProvider


def _seed_course(tmp_path):
    from app.db import Database

    db = Database(path=tmp_path / "agents.db")
    conn = db.connect()
    conn.execute(
        "INSERT INTO workspaces (id, created_at, last_seen_at) VALUES (1, ?, ?)",
        (db.utcnow(), db.utcnow()),
    )
    conn.execute(
        "INSERT INTO courses (id, workspace_id, title, exam_date, created_at) "
        "VALUES (1, 1, 'CS 210', ?, ?)",
        ((date.today() + __import__("datetime").timedelta(days=10)).isoformat(), db.utcnow()),
    )
    conn.execute(
        "INSERT INTO documents (id, title, filename, storage_path, created_at) "
        "VALUES ('doc_demo_graphs', 'Graphs', 'g.pdf', 'g.pdf', ?)",
        (db.utcnow(),),
    )
    conn.execute(
        "INSERT INTO pages (document_id, page_number, text) VALUES ('doc_demo_graphs', 4, ?)",
        ("Dijkstra's algorithm requires all edge weights to be non-negative.",),
    )
    conn.execute(
        "INSERT INTO chunks (chunk_key, document_id, page_number, chunk_index, text) "
        "VALUES ('g:4:0', 'doc_demo_graphs', 4, 0, "
        "'Dijkstra requires all edge weights to be non-negative.')"
    )
    conn.execute(
        "INSERT INTO course_documents (course_id, document_id) VALUES (1, 'doc_demo_graphs')"
    )
    for pos, name in enumerate(["Asymptotics", "Sorting", "Trees", "Graphs"]):
        conn.execute(
            "INSERT INTO topics (id, course_id, name, position) VALUES (?, 1, ?, ?)",
            (pos + 1, name, pos),
        )
    conn.commit()
    conn.close()
    return db


GOOD_CITATION = Citation(
    doc_id="doc_demo_graphs",
    page=4,
    quote="Dijkstra's algorithm requires all edge weights to be non-negative.",
)
BAD_CITATION = Citation(doc_id="doc_demo_graphs", page=4, quote="A claim that is not in the text.")


def test_verifier_rejects_bad_quote_without_llm_call(tmp_path):
    db = _seed_course(tmp_path)
    llm = FakeLLMProvider()  # empty queue: any LLM call would raise
    good, issues = verify_answer(
        db,
        llm,
        GroundedAnswer(answerable=True, answer="Bad", citations=[BAD_CITATION]),
        "SOURCES: none",
    )
    assert not good
    assert issues
    assert check_citations(db, [GOOD_CITATION]) == []


def test_verifier_repair_then_accept(tmp_path):
    db = _seed_course(tmp_path)
    llm = FakeLLMProvider(
        generation_items=[
            JudgeVerdict(verdict="unsupported", issues=["missing detail"]),
            JudgeVerdict(verdict="supported", issues=[]),
        ]
    )
    answer = GroundedAnswer(answerable=True, answer="Needs non-negative weights", citations=[GOOD_CITATION])
    first = verify_answer(db, llm, answer, "source")  # consumes first judge
    assert not first[0]
    second = verify_answer(db, llm, answer, "source")  # consumes second judge
    assert second[0]


def test_verifier_retry_limit_rejects_batch_questions(tmp_path):
    db = _seed_course(tmp_path)
    rubric = [RubricCriterion(criterion="States condition", points=3)]
    good = QuestionDraft(
        topic="Graphs", prompt="What weights does Dijkstra need?",
        expected_answer="Non-negative", rubric=rubric, citations=[GOOD_CITATION],
    )
    bad = QuestionDraft(
        topic="Graphs", prompt="Unsupported?", expected_answer="X",
        rubric=rubric, citations=[BAD_CITATION],
    )
    llm = FakeLLMProvider(
        generation_items=[{"verdicts": [{"index": 0, "verdict": "supported", "issues": []}]}]
    )  # only one judge response; VERIFY_MAX_ATTEMPTS=2 means at most one repair, then drop
    rejected = verify_questions_batch(db, llm, [good, bad], "source")
    assert 1 in rejected  # deterministic rejection, no LLM call
    assert 0 not in rejected


def test_verifier_grade_arithmetic_and_rejection(tmp_path):
    db = _seed_course(tmp_path)
    rubric = [RubricCriterion(criterion="States condition", points=3)]
    wrong = GradeDraft(
        rubric_results=[RubricResult(criterion_index=0, points=3, explanation="ok")],
        awarded_points=5, feedback="bad sum", missing_points=[], citations=[GOOD_CITATION],
    )
    llm = FakeLLMProvider()
    ok, issues = verify_grade(
        db, llm, wrong, rubric, "source", question="What weights?", student_answer="Non-negative weights"
    )
    assert not ok
    assert any("awarded_points" in i for i in issues)
    correct = wrong.model_copy(update={"awarded_points": 3})
    llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    assert verify_grade(
        db, llm, correct, rubric, "source", question="What weights?", student_answer="Non-negative weights"
    )[0]
    judge_call = llm._calls[-1]
    assert "What weights?" in judge_call["user"]
    assert "Non-negative weights" in judge_call["user"]
    assert validate_grade(correct, rubric) == []


def test_verifier_probe_detects_false_claim(tmp_path):
    db = _seed_course(tmp_path)
    llm = FakeLLMProvider(generation_items=[JudgeVerdict(verdict="unsupported", issues=["contradicted"])])
    claim = "Dijkstra's algorithm remains correct on graphs with negative edge weights."
    good, issues = verify_probe(db, llm, claim, GOOD_CITATION, "source")
    assert not good
    assert issues


def test_quiz_draft_repair_and_grade(tmp_path):
    rubric = [RubricCriterion(criterion="Condition", points=2)]
    draft = QuestionDraft(
        topic="Graphs", prompt="P?", expected_answer="A", rubric=rubric, citations=[GOOD_CITATION]
    )
    llm = FakeLLMProvider(
        generation_items=[
            {"questions": [draft.model_dump()]},
            {"question": draft.model_dump()},
            {
                "rubric_results": [{"criterion_index": 0, "points": 2, "explanation": "ok"}],
                "awarded_points": 2, "feedback": "good", "missing_points": [],
                "citations": [GOOD_CITATION.model_dump()],
            },
        ]
    )
    assert draft_questions(llm, ["Graphs"], "source", 1) == [draft]
    assert repair_question(llm, draft, ["fix"], "source") == draft
    grade = grade_answer(llm, draft, "Non-negative weights", "source")
    assert grade.awarded_points == 2


def test_planner_schedule_and_diff(tmp_path):
    db = _seed_course(tmp_path)
    conn = db.connect()
    conn.execute(
        "INSERT INTO mastery (course_id, topic, attempts, points_earned, points_possible, updated_at) "
        "VALUES (1, 4, 2, 1, 10, ?)", (db.utcnow(),)
    )
    conn.commit()
    conn.close()
    today = date(2026, 12, 24)
    for offset, expected_days in [("-1", 1), ("0", 1), ("1", 2), ("10", 11), ("40", 14)]:
        exam = (today + __import__("datetime").timedelta(days=int(offset))).isoformat()
        plan = build_schedule(db, 1, exam, today=today)
        assert plan["days"] == expected_days
    plan = build_schedule(db, 1, "2027-01-03", today=today)
    # weakest topic (Graphs) first and allocated more minutes than strongest
    assert plan["schedule"][0]["items"][0]["topic"] == "Graphs"
    first = replan(db, 1, "initial", "2027-01-03")
    assert first["version"] == 1
    assert "Initial" in first["reason_text"]
    second = replan(db, 1, "quiz_graded", "2027-01-05")
    assert second["version"] == 2
    diff = plan_diff(first, second)
    assert isinstance(diff["changes"], list)
    assert diff["reason_text"]


def test_validate_grade_rejects_invalid_rubric_totals(tmp_path):
    from app.agents.verifier import verify_summary
    from app.contracts import Citation

    db = _seed_course(tmp_path)
    llm = FakeLLMProvider()  # no LLM call should be needed for invalid totals
    for rubric in (
        [RubricCriterion(criterion="Zero", points=0)],
        [RubricCriterion(criterion="Negative", points=-2)],
        [],
    ):
        grade = GradeDraft(
            rubric_results=[],
            awarded_points=0,
            feedback="bad rubric",
            missing_points=[],
            citations=[GOOD_CITATION],
        )
        issues = validate_grade(grade, rubric)
        assert any("positive" in issue or "empty" in issue for issue in issues), issues

    rubric = [
        RubricCriterion(criterion="One", points=2),
        RubricCriterion(criterion="Two", points=2),
    ]
    duplicate = GradeDraft(
        rubric_results=[
            RubricResult(criterion_index=0, points=2, explanation="first"),
            RubricResult(criterion_index=0, points=2, explanation="again"),
        ],
        awarded_points=4,
        feedback="duplicate criterion",
        missing_points=[],
        citations=[GOOD_CITATION],
    )
    issues = validate_grade(duplicate, rubric)
    assert any("Duplicate criterion_index" in issue for issue in issues)
    ok, _ = verify_grade(db, llm, duplicate, rubric, "source")
    assert not ok

    good_summary = "Dijkstra requires all edge weights to be non-negative."
    verified, issues = verify_summary(db, good_summary, [GOOD_CITATION])
    assert verified is True and issues == []
    bad, issues = verify_summary(
        db,
        good_summary,
        [Citation(doc_id="doc_demo_graphs", page=4, quote="Not on the page.")],
    )
    assert bad is False and any("Quote not found" in issue for issue in issues)
    empty, issues = verify_summary(db, "", [GOOD_CITATION])
    assert empty is False and any("empty" in issue for issue in issues)
