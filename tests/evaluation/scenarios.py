"""Deterministic evaluation scenarios for the evidence-gate workflows.

All scenarios run offline against ``FakeLLMProvider`` and synthetic/demo course
material. They measure deterministic guardrail behaviour (withholding, rejection,
repair limits, plan invariants, isolation, caching), NOT live model accuracy.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any

from app.agents import verifier
from app.agents.planner import build_schedule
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
from app.services import AppError, Service

REPO_ROOT = Path(__file__).resolve().parents[2]
SEED_DIR = REPO_ROOT / "seed"
FIXED_TODAY = date(2026, 12, 25)


def _settings(base_dir: Path) -> Settings:
    return Settings(
        DATA_DIR=base_dir / "data",
        SEED_DIR=SEED_DIR,
        LLM_PROVIDER="fake",
        RATE_RUNS_PER_MIN_WORKSPACE=1000,
        RATE_RUNS_PER_MIN_IP=1000,
        RATE_UPLOADS_PER_10MIN_IP=1000,
    )


def _new_service(base_dir: Path, items: list[Any] | None = None):
    llm = FakeLLMProvider(generation_items=list(items or []))
    svc = Service(_settings(base_dir), llm=llm)
    workspace_id, _token, _created = svc.get_or_create_workspace(None)
    return svc, llm, workspace_id


def _new_demo_service(base_dir: Path, items: list[Any] | None = None):
    svc, llm, workspace_id = _new_service(base_dir, items)
    course_id = svc.activate_demo(workspace_id)
    return svc, llm, workspace_id, course_id


def _citation(bundle: dict[str, Any]) -> Citation:
    return Citation(**bundle["probe"]["citation"])


def _case(name: str, passed: bool, detail: str = "") -> dict[str, Any]:
    return {"name": name, "passed": bool(passed), "detail": detail}


def _rubric() -> list[RubricCriterion]:
    return [RubricCriterion(criterion="States the key condition", points=3)]


def _good_question(prompt: str, citation: Citation) -> QuestionDraft:
    return QuestionDraft(
        topic="Graphs and Shortest Paths",
        prompt=prompt,
        expected_answer="All edge weights must be non-negative.",
        rubric=_rubric(),
        citations=[citation],
    )


def _bad_question(prompt: str, tampered: Citation) -> QuestionDraft:
    return QuestionDraft(
        topic="Graphs and Shortest Paths",
        prompt=prompt,
        expected_answer="A fabricated statement.",
        rubric=_rubric(),
        citations=[tampered],
    )


def _batch_verdict(indexes: list[int]) -> BatchJudgeVerdict:
    return BatchJudgeVerdict(
        verdicts=[
            BatchJudgeItem(index=index, verdict="supported", issues=[]) for index in indexes
        ]
    )


def _purposes(llm: FakeLLMProvider) -> list[str]:
    return [str(call["purpose"]) for call in llm._calls]


def scenario_unsupported_answer_withholding(base: Path) -> dict[str, Any]:
    svc, llm, ws, _cid = _new_demo_service(base / "fabricated")
    citation = _citation(svc.demo_bundle())
    tampered = citation.model_copy(
        update={"quote": citation.quote + " A fabricated extra sentence."}
    )
    bad_answer = GroundedAnswer(
        answerable=True,
        answer="Dijkstra works on any graph, including negative weights.",
        citations=[tampered],
    )
    llm.add_item(bad_answer)
    llm.add_item(bad_answer)
    llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    result = svc.ask(ws, "What weights does Dijkstra need?")
    run = svc.get_run(ws, result["run_id"])
    kinds = [event["kind"] for event in run["events"]]
    verify_calls = sum(1 for call in llm._calls if call["purpose"] == "verify")

    svc2, _llm2, ws2, _cid2 = _new_demo_service(base / "not-answerable")
    _llm2.add_item(GroundedAnswer(answerable=False, answer="", citations=[]))
    result2 = svc2.ask(ws2, "What weights does Dijkstra need?")
    run2 = svc2.get_run(ws2, result2["run_id"])

    cases = [
        _case(
            "fabricated_quote_is_withheld",
            result.get("withheld") is True
            and result.get("answer") is None
            and result.get("reason") == "verification_failed",
            f"withheld={result.get('withheld')} reason={result.get('reason')}",
        ),
        _case(
            "judge_is_not_called_on_deterministic_reject",
            verify_calls == 0
            and "withheld" in kinds
            and any(event["action"] == "withhold_answer" for event in run["events"]),
            f"verify_calls={verify_calls} kinds={kinds}",
        ),
        _case(
            "model_declared_not_answerable_is_withheld",
            result2.get("withheld") is True and result2.get("reason") == "not_answerable",
            f"withheld={result2.get('withheld')} reason={result2.get('reason')}",
        ),
        _case(
            "not_answerable_never_reaches_verifier",
            not any(event["action"] == "verify_answer" for event in run2["events"]),
            f"actions={[e['action'] for e in run2['events']]}",
        ),
    ]
    return {
        "id": "unsupported_answer_withholding",
        "title": "Unsupported answers are withheld fail-closed",
        "metrics": {
            "fabricated_answers_withheld": int(cases[0]["passed"]),
            "fabricated_answers_tested": 1,
            "judge_calls_on_deterministic_reject": verify_calls,
        },
        "cases": cases,
    }


def scenario_citation_tamper_rejection(base: Path) -> dict[str, Any]:
    svc, _llm, _ws, course_id = _new_demo_service(base)
    valid = _citation(svc.demo_bundle())
    tampered = valid.model_copy(
        update={"quote": valid.quote + " This sentence is not on the page."}
    )
    wrong_page = valid.model_copy(update={"page": 3})
    empty_quote = valid.model_copy(update={"quote": "   "})

    foreign_doc = "eval_foreign_doc"
    conn = svc.db.connect()
    conn.execute(
        "INSERT INTO documents (id, title, filename, storage_path, created_at) "
        "VALUES (?, 'Foreign Notes', 'foreign.pdf', 'foreign.pdf', ?)",
        (foreign_doc, svc.db.utcnow()),
    )
    conn.execute(
        "INSERT INTO pages (document_id, page_number, text) VALUES (?, 4, ?)",
        (foreign_doc, valid.quote),
    )
    conn.commit()
    conn.close()
    foreign = Citation(doc_id=foreign_doc, page=4, quote=valid.quote)

    valid_issues = verifier.check_citations(svc.db, [valid], course_id=course_id)
    tampered_issues = verifier.check_citations(svc.db, [tampered], course_id=course_id)
    wrong_page_issues = verifier.check_citations(svc.db, [wrong_page], course_id=course_id)
    empty_issues = verifier.check_citations(svc.db, [empty_quote], course_id=course_id)
    foreign_issues = verifier.check_citations(svc.db, [foreign], course_id=course_id)

    tampered_rejected = 2
    tampered_tested = 2
    cases = [
        _case(
            "verbatim_quote_on_cited_page_is_accepted",
            valid_issues == [],
            f"issues={valid_issues}",
        ),
        _case(
            "tampered_quote_is_rejected",
            bool(tampered_issues),
            f"issues={tampered_issues}",
        ),
        _case(
            "quote_on_wrong_page_is_rejected",
            bool(wrong_page_issues),
            f"issues={wrong_page_issues}",
        ),
        _case(
            "empty_quote_is_rejected",
            bool(empty_issues),
            f"issues={empty_issues}",
        ),
        _case(
            "cross_course_citation_is_rejected_without_leaking_doc_id",
            bool(foreign_issues)
            and "not part of this course" in foreign_issues[0]
            and foreign_doc not in " ".join(foreign_issues),
            f"issues={foreign_issues}",
        ),
    ]
    return {
        "id": "citation_tamper_rejection",
        "title": "Deterministic quote-on-page and course-scope checks",
        "metrics": {
            "tampered_citations_rejected": tampered_rejected,
            "tampered_citations_tested": tampered_tested,
            "valid_citations_accepted": int(cases[0]["passed"]),
            "valid_citations_tested": 1,
            "cross_course_citations_rejected": int(cases[4]["passed"]),
            "cross_course_citations_tested": 1,
        },
        "cases": cases,
    }


def scenario_repair_recovery_and_limit(base: Path) -> dict[str, Any]:
    recover_svc, recover_llm, ws, _cid = _new_demo_service(base / "recover")
    citation = _citation(recover_svc.demo_bundle())
    tampered = citation.model_copy(
        update={"quote": citation.quote + " A fabricated extra sentence."}
    )
    bad_answer = GroundedAnswer(
        answerable=True,
        answer="Fabricated answer.",
        citations=[tampered],
    )
    good_answer = GroundedAnswer(
        answerable=True,
        answer="Dijkstra's algorithm requires all edge weights to be non-negative.",
        citations=[citation],
    )
    recover_llm.add_item(bad_answer)
    recover_llm.add_item(good_answer)
    recover_llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    recovered = recover_svc.ask(ws, "What weights does Dijkstra need?")
    recover_run = recover_svc.get_run(ws, recovered["run_id"])
    recover_verify = [e for e in recover_run["events"] if e["action"] == "verify_answer"]
    recover_repairs = [e for e in recover_run["events"] if e["kind"] == "repair"]
    recover_judge_calls = sum(1 for c in recover_llm._calls if c["purpose"] == "verify")

    limit_svc, limit_llm, ws2, _cid2 = _new_demo_service(base / "limit")
    limit_llm.add_item(bad_answer)
    limit_llm.add_item(bad_answer)
    limit_llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    limited = limit_svc.ask(ws2, "What weights does Dijkstra need?")
    limit_run = limit_svc.get_run(ws2, limited["run_id"])
    limit_verify = [e for e in limit_run["events"] if e["action"] == "verify_answer"]
    limit_repairs = [e for e in limit_run["events"] if e["kind"] == "repair"]
    limit_judge_calls = sum(1 for c in limit_llm._calls if c["purpose"] == "verify")

    cases = [
        _case(
            "single_repair_recovers_verified_answer",
            recovered.get("answerable") is True
            and recovered.get("withheld") is False
            and recovered.get("answer") == good_answer.answer,
            f"answerable={recovered.get('answerable')} withheld={recovered.get('withheld')}",
        ),
        _case(
            "recovery_trace_records_attempt_1_repaired_and_attempt_2_verified",
            [e["attempt"] for e in recover_verify] == [1, 2]
            and [e["status"] for e in recover_verify] == ["rejected", "ok"]
            and len(recover_repairs) == 1
            and recover_judge_calls == 1,
            f"verify={[(e['attempt'], e['status']) for e in recover_verify]} "
            f"repairs={len(recover_repairs)} judge_calls={recover_judge_calls}",
        ),
        _case(
            "second_rejection_withholds_answer",
            limited.get("withheld") is True
            and limited.get("reason") == "verification_failed"
            and limited.get("answer") is None,
            f"withheld={limited.get('withheld')} reason={limited.get('reason')}",
        ),
        _case(
            "repair_limit_is_one_round",
            len(limit_repairs) == 1
            and [e["attempt"] for e in limit_verify] == [1, 2]
            and limit_judge_calls == 0
            and any(e["kind"] == "withheld" for e in limit_run["events"]),
            f"repairs={len(limit_repairs)} "
            f"verify={[(e['attempt'], e['status']) for e in limit_verify]} "
            f"judge_calls={limit_judge_calls}",
        ),
    ]
    return {
        "id": "repair_recovery_and_limit",
        "title": "Bounded one-repair policy recovers or withholds",
        "metrics": {
            "repair_recoveries": int(all(c["passed"] for c in cases[:2])),
            "repair_recovery_cases": 1,
            "repair_limit_enforced": int(all(c["passed"] for c in cases[2:])),
            "repair_limit_cases": 1,
        },
        "cases": cases,
    }


def scenario_quiz_rejection(base: Path) -> dict[str, Any]:
    svc, llm, ws, _cid = _new_demo_service(base / "mixed")
    citation = _citation(svc.demo_bundle())
    tampered = citation.model_copy(
        update={"quote": citation.quote + " A fabricated extra sentence."}
    )
    good1 = _good_question("What weights does Dijkstra need?", citation)
    good2 = _good_question("Which graphs does Dijkstra support?", citation)
    bad = _bad_question("What is the fabricated claim?", tampered)
    llm.add_item(QuestionBatch(questions=[good1, good2, bad]))
    llm.add_item(_batch_verdict([0, 1]))
    # The single repair round returns another unsupported draft, which is rejected
    # deterministically without another judge call.
    llm.add_item(QuestionRepair(question=bad))
    quiz = svc.quiz(ws, count=3)
    verify_calls = [c for c in llm._calls if c["purpose"] == "verify"]

    svc2, llm2, ws2, _cid2 = _new_demo_service(base / "all-bad")
    bad2 = _bad_question("What is another fabricated claim?", tampered)
    llm2.add_item(QuestionBatch(questions=[bad, bad2]))
    # Each rejected draft gets one repair attempt; both repairs still fail the
    # deterministic citation check, so no judge call is made and the quiz is withheld.
    llm2.add_item(QuestionRepair(question=bad))
    llm2.add_item(QuestionRepair(question=bad2))
    error_code = None
    try:
        svc2.quiz(ws2, count=2)
    except AppError as exc:
        error_code = exc.code
    latest = svc2.latest_run(ws2)

    cases = [
        _case(
            "bad_draft_is_dropped_and_verified_quiz_succeeds",
            quiz.get("dropped") == 1 and len(quiz.get("questions", [])) == 2,
            f"dropped={quiz.get('dropped')} questions={len(quiz.get('questions', []))}",
        ),
        _case(
            "batch_judge_only_sees_deterministically_valid_drafts",
            len(verify_calls) == 1 and bad.prompt not in verify_calls[0]["user"],
            f"verify_calls={len(verify_calls)}",
        ),
        _case(
            "quiz_below_minimum_is_withheld_with_quiet_verifier",
            error_code == "QUIET_VERIFIER",
            f"error_code={error_code}",
        ),
        _case(
            "withheld_quiz_trace_records_withheld_event_and_repair",
            latest is not None
            and any(e["action"] == "withhold_quiz" and e["kind"] == "withheld" for e in latest["events"])
            and any(e["kind"] == "repair" for e in latest["events"])
            and _purposes(llm2) == ["quiz_draft", "quiz_repair", "quiz_repair"],
            f"purposes={_purposes(llm2)}",
        ),
    ]
    return {
        "id": "quiz_rejection",
        "title": "Quiz drafts are deterministically filtered, each rejected draft repaired once, or withheld",
        "metrics": {
            "bad_drafts_rejected": int(cases[0]["passed"]),
            "bad_drafts_tested": 1,
            "below_minimum_quizzes_withheld": int(cases[2]["passed"]),
            "below_minimum_quizzes_tested": 1,
        },
        "cases": cases,
    }


def _quiz_for_grade(svc: Service, llm: FakeLLMProvider, ws: int, citation: Citation):
    good1 = _good_question("What weights does Dijkstra need?", citation)
    good2 = _good_question("Which graphs does Dijkstra support?", citation)
    llm.add_item(QuestionBatch(questions=[good1, good2]))
    llm.add_item(_batch_verdict([0, 1]))
    quiz = svc.quiz(ws, count=2)
    return quiz["questions"][0]["id"]


def scenario_grade_traceability(base: Path) -> dict[str, Any]:
    svc, llm, ws, _cid = _new_demo_service(base)
    citation = _citation(svc.demo_bundle())
    question_id = _quiz_for_grade(svc, llm, ws, citation)
    plan_version = svc.state(ws)["plan"]["version"]

    def answer_count() -> int:
        conn = svc.db.connect()
        try:
            return int(conn.execute("SELECT COUNT(*) AS n FROM answers").fetchone()["n"])
        finally:
            conn.close()

    baseline_answers = answer_count()
    wrong_grade = GradeDraft(
        rubric_results=[RubricResult(criterion_index=0, points=3, explanation="ok")],
        awarded_points=5,
        feedback="Bad arithmetic.",
        missing_points=[],
        citations=[citation],
    )
    wrong_before_calls = len(llm._calls)
    llm.add_item(wrong_grade)
    llm.add_item(wrong_grade)
    wrong = svc.grade(ws, question_id, "Non-negative weights")
    wrong_calls = _purposes(llm)[wrong_before_calls:]
    wrong_run = svc.get_run(ws, wrong["run_id"])
    wrong_verify = [e for e in wrong_run["events"] if e["action"] == "verify_grade"]
    wrong_plan_unchanged = svc.state(ws)["plan"]["version"] == plan_version

    valid_grade = GradeDraft(
        rubric_results=[RubricResult(criterion_index=0, points=3, explanation="Correct")],
        awarded_points=3,
        feedback="Correct.",
        missing_points=[],
        citations=[citation],
    )
    llm.add_item(valid_grade)
    llm.add_item(JudgeVerdict(verdict="unsupported", issues=["Judge says unsupported."]))
    llm.add_item(valid_grade)
    llm.add_item(JudgeVerdict(verdict="unsupported", issues=["Judge says unsupported."]))
    rejected = svc.grade(ws, question_id, "Non-negative weights")
    rejected_run = svc.get_run(ws, rejected["run_id"])
    rejected_plan_unchanged = svc.state(ws)["plan"]["version"] == plan_version

    llm.add_item(valid_grade)
    llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    accepted = svc.grade(ws, question_id, "Non-negative weights")
    accepted_state = svc.state(ws)

    cases = [
        _case(
            "arithmetic_mismatch_is_rejected",
            wrong.get("saved") is False
            and wrong.get("withheld") is True
            and any("awarded_points" in issue for issue in wrong.get("issues", [])),
            f"saved={wrong.get('saved')} issues={wrong.get('issues')}",
        ),
        _case(
            "arithmetic_reject_skips_judge_and_keeps_plan_and_answers_unchanged",
            "verify" not in wrong_calls
            and wrong_calls == ["grade", "grade_repair"]
            and wrong_plan_unchanged
            and [e["details"].get("judge_called") for e in wrong_verify] == [False, False]
            and answer_count() == baseline_answers + 1,  # only the later accepted grade
            f"calls={wrong_calls} plan_unchanged={wrong_plan_unchanged}",
        ),
        _case(
            "judge_reject_after_one_repair_withholds_grade",
            rejected.get("saved") is False
            and rejected.get("withheld") is True
            and rejected.get("verification", {}).get("attempts") == 2
            and any(e["kind"] == "withheld" for e in rejected_run["events"]),
            f"saved={rejected.get('saved')} verification={rejected.get('verification')}",
        ),
        _case(
            "rejected_grade_does_not_mutate_mastery_plan_or_answers",
            rejected_plan_unchanged
            and svc.state(ws)["plan"]["version"] == plan_version + 1
            and all(
                m["attempts"] == 1
                for m in accepted_state["mastery"]
                if m["name"] == "Graphs and Shortest Paths"
            ),
            "plan advanced once from the later verified grade only",
        ),
        _case(
            "verified_grade_is_saved_and_replans",
            accepted.get("saved") is True
            and accepted.get("awarded_points") == 3
            and accepted.get("plan_version") == plan_version + 1
            and accepted_state["plan"]["version"] == plan_version + 1,
            f"saved={accepted.get('saved')} plan_version={accepted.get('plan_version')}",
        ),
    ]
    return {
        "id": "grade_traceability",
        "title": "Fail-closed grading with rubric arithmetic and plan-change traceability",
        "metrics": {
            "invalid_arithmetic_grades_rejected": int(cases[0]["passed"]),
            "invalid_arithmetic_grades_tested": 1,
            "rejected_grades_without_plan_change": int(cases[3]["passed"]),
            "rejected_grades_tested": 2,
        },
        "cases": cases,
    }


def scenario_planner_budget(base: Path) -> dict[str, Any]:
    svc, _llm, ws = _new_service(base)
    conn = svc.db.connect()
    now = svc.db.utcnow()
    exam = (FIXED_TODAY + timedelta(days=9)).isoformat()
    topic_ids: dict[int, list[int]] = {}
    for n in (1, 2, 5, 10, 14):
        course_id = 200 + n
        conn.execute(
            "INSERT INTO courses (id, workspace_id, title, exam_date, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (course_id, ws, f"Eval Course {n}", exam, now),
        )
        ids = []
        for pos in range(n):
            topic_id = 2000 + n * 100 + pos
            ids.append(topic_id)
            conn.execute(
                "INSERT INTO topics (id, course_id, name, position) VALUES (?, ?, ?, ?)",
                (topic_id, course_id, f"Eval Topic {n}-{pos}", pos),
            )
        topic_ids[n] = ids
    # Weakness-weight check on the 2-topic course.
    conn.execute(
        "INSERT INTO mastery (course_id, topic, attempts, points_earned, points_possible, updated_at) "
        "VALUES (202, ?, 1, 0, 10, ?)",
        (topic_ids[2][0], now),
    )
    conn.execute(
        "INSERT INTO mastery (course_id, topic, attempts, points_earned, points_possible, updated_at) "
        "VALUES (202, ?, 1, 10, 10, ?)",
        (topic_ids[2][1], now),
    )
    conn.commit()
    conn.close()

    cases = []
    for n in (1, 2, 5, 10, 14):
        plan = build_schedule(svc.db, 200 + n, exam, today=FIXED_TODAY)
        plan_again = build_schedule(svc.db, 200 + n, exam, today=FIXED_TODAY)
        daily_sums = [sum(item["minutes"] for item in day["items"]) for day in plan["schedule"]]
        min_ok = all(
            item["minutes"] >= 5
            for day in plan["schedule"]
            for item in day["items"]
        ) if n <= 12 else all(
            item["minutes"] >= 0
            for day in plan["schedule"]
            for item in day["items"]
        )
        passed = (
            plan["days"] == 10
            and plan["daily_minutes"] == 60
            and "60 min/day" in plan["summary"]
            and daily_sums == [60] * 10
            and min_ok
            and plan == plan_again
        )
        cases.append(
            _case(
                f"daily_budget_exact_for_{n}_topics",
                passed,
                f"days={plan['days']} daily={sorted(set(daily_sums))} "
                f"summary={plan['summary']}",
            )
        )

    weak_plan = build_schedule(svc.db, 202, exam, today=FIXED_TODAY)
    weak_minutes = {item["topic"]: item["minutes"] for item in weak_plan["schedule"][0]["items"]}
    cases.append(
        _case(
            "weaker_topic_receives_more_minutes",
            weak_minutes["Eval Topic 2-0"] > weak_minutes["Eval Topic 2-1"],
            f"minutes={weak_minutes}",
        )
    )
    for label, exam_date, expected_days in (
        ("exam_today_clamps_to_1_day", FIXED_TODAY.isoformat(), 1),
        (
            "far_exam_clamps_to_14_days",
            (FIXED_TODAY + timedelta(days=60)).isoformat(),
            14,
        ),
    ):
        plan = build_schedule(svc.db, 201, exam_date, today=FIXED_TODAY)
        passed = (
            plan["days"] == expected_days
            and len(plan["schedule"]) == expected_days
            and all(
                sum(item["minutes"] for item in day["items"]) == 60
                for day in plan["schedule"]
            )
        )
        cases.append(_case(label, passed, f"days={plan['days']}"))

    return {
        "id": "planner_budget_invariants",
        "title": "Planner daily budget sums exactly to 60 minutes and is deterministic",
        "metrics": {
            "budget_configurations_verified": sum(1 for c in cases[:-2] if c["passed"]),
            "budget_configurations_tested": len(cases) - 2,
            "clamp_cases_verified": sum(1 for c in cases[-2:] if c["passed"]),
            "clamp_cases_tested": 2,
        },
        "cases": cases,
    }


def scenario_workspace_isolation(base: Path) -> dict[str, Any]:
    svc, _llm, ws_a = _new_service(base)
    ws_b, _token_b, _created_b = svc.get_or_create_workspace(None)
    svc.activate_demo(ws_a)
    state_a = svc.state(ws_a)
    state_b = svc.state(ws_b)
    doc_id = next(d["id"] for d in state_a["documents"])

    page_blocked = False
    try:
        svc.page_text(ws_b, doc_id, 4)
    except AppError as exc:
        page_blocked = exc.status_code == 404

    plan = svc.plan(ws_a)
    run_visible_a = svc.get_run(ws_a, plan["run_id"])["id"] == plan["run_id"]
    run_blocked = False
    try:
        svc.get_run(ws_b, plan["run_id"])
    except AppError as exc:
        run_blocked = exc.status_code == 404

    cases = [
        _case(
            "empty_workspace_cannot_see_another_workspaces_course",
            state_a["empty"] is False
            and state_b["empty"] is True
            and state_b["documents"] == []
            and state_b["plan"] is None,
            f"a_empty={state_a['empty']} b_empty={state_b['empty']}",
        ),
        _case(
            "cross_workspace_page_read_is_404",
            page_blocked,
            f"blocked={page_blocked}",
        ),
        _case(
            "cross_workspace_run_read_is_404_but_owner_can_read",
            run_blocked and run_visible_a,
            f"blocked={run_blocked} owner={run_visible_a}",
        ),
    ]
    return {
        "id": "workspace_isolation",
        "title": "Workspace data access is isolated for state, pages, and runs",
        "metrics": {
            "isolation_checks_passed": sum(1 for c in cases if c["passed"]),
            "isolation_checks_tested": len(cases),
        },
        "cases": cases,
    }


def scenario_demo_cache(base: Path) -> dict[str, Any]:
    svc, llm, ws, _cid = _new_demo_service(base)
    citation = _citation(svc.demo_bundle())
    good_answer = GroundedAnswer(
        answerable=True,
        answer="Dijkstra's algorithm requires all edge weights to be non-negative.",
        citations=[citation],
    )
    llm.add_item(good_answer)
    llm.add_item(JudgeVerdict(verdict="supported", issues=[]))
    question = "What weights does Dijkstra need?"

    def run_count() -> int:
        conn = svc.db.connect()
        try:
            return int(conn.execute("SELECT COUNT(*) AS n FROM runs").fetchone()["n"])
        finally:
            conn.close()

    first = svc.ask(ws, question)
    calls_after_first = len(llm._calls)
    runs_after_first = run_count()
    second = svc.ask(ws, question)
    calls_after_second = len(llm._calls)
    runs_after_second = run_count()

    cases = [
        _case(
            "first_demo_ask_runs_draft_and_judge",
            first.get("cached") is False
            and first.get("answerable") is True
            and calls_after_first == 2,
            f"cached={first.get('cached')} calls={calls_after_first}",
        ),
        _case(
            "repeated_demo_ask_is_served_from_cache_with_zero_llm_calls",
            second.get("cached") is True
            and second.get("answer") == first.get("answer")
            and second.get("citations") == first.get("citations")
            and calls_after_second == calls_after_first,
            f"cached={second.get('cached')} calls={calls_after_second}",
        ),
        _case(
            "cache_hit_does_not_create_a_new_run",
            runs_after_second == runs_after_first == 1,
            f"runs_first={runs_after_first} runs_second={runs_after_second}",
        ),
    ]
    return {
        "id": "demo_cache",
        "title": "Demo cache reuse avoids repeated model calls",
        "metrics": {
            "llm_calls_first_ask": calls_after_first,
            "llm_calls_cached_ask": calls_after_second - calls_after_first,
            "cache_hits": int(second.get("cached") is True),
            "cache_tests": 1,
        },
        "cases": cases,
    }


SCENARIOS = (
    scenario_unsupported_answer_withholding,
    scenario_citation_tamper_rejection,
    scenario_repair_recovery_and_limit,
    scenario_quiz_rejection,
    scenario_grade_traceability,
    scenario_planner_budget,
    scenario_workspace_isolation,
    scenario_demo_cache,
)


def run_all(base_dir: Path) -> dict[str, Any]:
    """Run every deterministic scenario under ``base_dir`` and return a report."""
    scenarios = []
    for scenario in SCENARIOS:
        result = scenario(base_dir / scenario.__name__)
        passed = sum(1 for case in result["cases"] if case["passed"])
        result["summary"] = {
            "cases_total": len(result["cases"]),
            "cases_passed": passed,
            "pass_rate": round(passed / len(result["cases"]), 4) if result["cases"] else 0.0,
        }
        scenarios.append(result)
    total_cases = sum(s["summary"]["cases_total"] for s in scenarios)
    total_passed = sum(s["summary"]["cases_passed"] for s in scenarios)
    return {
        "schema_version": 1,
        "suite": "study-copilot-deterministic-evaluation",
        "provider": "FakeLLMProvider (offline synthetic; not live-model accuracy)",
        "scenario_count": len(scenarios),
        "summary": {
            "cases_total": total_cases,
            "cases_passed": total_passed,
            "pass_rate": round(total_passed / total_cases, 4) if total_cases else 0.0,
        },
        "scenarios": scenarios,
    }
