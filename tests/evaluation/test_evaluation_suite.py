"""Pytest wrapper ensuring the offline evaluation suite and committed report stay fresh."""

import json
from pathlib import Path

from tests.evaluation.run_evaluation import render_markdown
from tests.evaluation.scenarios import SCENARIOS, run_all

EVALUATION_DIR = Path(__file__).resolve().parent


def test_evaluation_suite_passes_all_deterministic_checks(tmp_path):
    first = run_all(tmp_path / "first")
    second = run_all(tmp_path / "second")
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert first["schema_version"] == 1
    assert "not live-model accuracy" in first["provider"]
    assert first["scenario_count"] == len(SCENARIOS) == 8
    assert {scenario["id"] for scenario in first["scenarios"]} == {
        "unsupported_answer_withholding",
        "citation_tamper_rejection",
        "repair_recovery_and_limit",
        "quiz_rejection",
        "grade_traceability",
        "planner_budget_invariants",
        "workspace_isolation",
        "demo_cache",
    }
    for scenario in first["scenarios"]:
        assert scenario["cases"], scenario["id"]
        assert scenario["summary"]["cases_passed"] == scenario["summary"]["cases_total"], (
            scenario["id"],
            [case for case in scenario["cases"] if not case["passed"]],
        )
    summary = first["summary"]
    assert summary["cases_total"] == 36
    assert summary["cases_passed"] == summary["cases_total"]
    assert summary["pass_rate"] == 1.0


def test_committed_evaluation_artifacts_match_generator(tmp_path):
    fresh = run_all(tmp_path)
    committed_json = json.loads(
        (EVALUATION_DIR / "latest_report.json").read_text(encoding="utf-8")
    )
    assert committed_json == fresh
    committed_markdown = (EVALUATION_DIR / "latest_report.md").read_text(encoding="utf-8")
    assert committed_markdown == render_markdown(fresh)
