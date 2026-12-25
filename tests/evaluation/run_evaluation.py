"""Run the offline deterministic evaluation suite and emit JSON/Markdown reports.

Usage:
    python -m tests.evaluation.run_evaluation
    python -m tests.evaluation.run_evaluation --json-out tests/evaluation/latest_report.json \
        --markdown-out tests/evaluation/latest_report.md
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

from tests.evaluation.scenarios import run_all


def _metrics_text(metrics: dict[str, Any]) -> str:
    return ", ".join(f"{key}={value}" for key, value in metrics.items())


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Study Copilot — Deterministic Evaluation Report",
        "",
        f"- Suite: `{report['suite']}` (schema v{report['schema_version']})",
        f"- Provider: {report['provider']}",
        "- How to reproduce: `python -m tests.evaluation.run_evaluation`",
        "",
        "> These results come from an offline, synthetic `FakeLLMProvider` queue against",
        "> the demo course and deterministic guardrails. They are regression/invariant",
        "> measurements, **not** live Groq/Gemini accuracy or benchmark numbers.",
        "",
        "## Summary",
        "",
        f"- Scenarios: **{report['scenario_count']}**",
        f"- Deterministic checks passed: **{summary['cases_passed']} / "
        f"{summary['cases_total']}** ({summary['pass_rate'] * 100:.1f}%)",
        "",
        "## Scenario results",
        "",
        "| Scenario | Checks | Passed | Metrics |",
        "|---|---:|---:|---|",
    ]
    for scenario in report["scenarios"]:
        s = scenario["summary"]
        lines.append(
            f"| {scenario['title']} (`{scenario['id']}`) | {s['cases_total']} | "
            f"{s['cases_passed']} | {_metrics_text(scenario['metrics'])} |"
        )
    lines.extend(["", "## Check details", ""])
    for scenario in report["scenarios"]:
        lines.append(f"### {scenario['title']}")
        lines.append("")
        for case in scenario["cases"]:
            mark = "x" if case["passed"] else " "
            detail = f" — {case['detail']}" if case["detail"] else ""
            lines.append(f"- [{mark}] `{case['name']}`{detail}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--format", choices=("json", "markdown"), default="markdown",
        help="Output format to stdout when no output file is required.",
    )
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--markdown-out", type=Path, default=None)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="study-copilot-eval-") as tmp:
        report = run_all(Path(tmp))

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(render_markdown(report), encoding="utf-8")
    if not args.json_out and not args.markdown_out:
        if args.format == "json":
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(render_markdown(report), end="")
    elif args.format == "json" and not args.json_out:
        print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["summary"]["cases_passed"] == report["summary"]["cases_total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
