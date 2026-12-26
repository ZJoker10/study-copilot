"""Deterministic local demo server for ForgeHacks screenshots.

Development-only helper: runs the real FastAPI app with a deterministic
in-process LLM that returns grounded responses for the demo course, so the UI
can be exercised end-to-end without API keys or network access. Production
behaviour is unchanged.

Usage:
    LLM_PROVIDER=fake DATA_DIR=/tmp/opencode/forgehacks-demo-data \
        env -u PYTHONPATH .venv/bin/python scripts/dev_demo_server.py

Then open http://127.0.0.1:8123 (override with PORT=...).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pydantic import BaseModel  # noqa: E402

from app.contracts import (  # noqa: E402
    AnswerClaim,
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
    UploadOverview,
)
from app.llm.base import LLMResult, LLMUsage  # noqa: E402
from app.llm.fake import FakeLLMProvider  # noqa: E402

CIT_SORTING = Citation(
    doc_id="doc_demo_sorting",
    page=2,
    quote="By the Master Theorem this is Theta(n log n) in the best, average, and worst cases.",
)
CIT_ASYMP = Citation(
    doc_id="doc_demo_asymptotics",
    page=4,
    quote="For merge sort, a = 2, b = 2, and f(n) is Theta(n).",
)
CIT_DIJKSTRA = Citation(
    doc_id="doc_demo_graphs",
    page=4,
    quote="Dijkstra's algorithm requires all edge weights to be non-negative.",
)
CIT_BELLMAN = Citation(
    doc_id="doc_demo_graphs",
    page=3,
    quote=(
        "When negative edge weights are allowed, Dijkstra's algorithm can fail, "
        "and Bellman-Ford is needed instead."
    ),
)

MERGE_ANSWER = GroundedAnswer(
    answerable=True,
    answer=(
        "Merge sort runs in Theta(n log n) time in the best, average, and worst cases. "
        "Its recurrence is T(n) = 2T(n/2) + Theta(n), which the Master Theorem solves "
        "to Theta(n log n)."
    ),
    citations=[CIT_SORTING, CIT_ASYMP],
    claims=[
        AnswerClaim(
            claim="Merge sort runs in Theta(n log n) time in the best, average, and worst cases.",
            citation_indexes=[0],
        ),
        AnswerClaim(
            claim=(
                "Its recurrence is T(n) = 2T(n/2) + Theta(n), which the Master Theorem "
                "solves to Theta(n log n)."
            ),
            citation_indexes=[1],
        ),
    ],
)

QUIZ_QUESTIONS = [
    QuestionDraft(
        topic="Sorting and Quicksort",
        prompt="What is the worst-case time complexity of merge sort, and why?",
        expected_answer=(
            "Theta(n log n), because the recurrence T(n) = 2T(n/2) + Theta(n) is solved "
            "by the Master Theorem."
        ),
        rubric=[
            RubricCriterion(criterion="States Theta(n log n) as the worst-case time complexity", points=2),
            RubricCriterion(criterion="Mentions the recurrence or the Master Theorem", points=1),
        ],
        citations=[CIT_SORTING],
    ),
    QuestionDraft(
        topic="Graphs and Shortest Paths",
        prompt=(
            "What edge-weight condition does Dijkstra's algorithm require, and which "
            "algorithm handles negative edge weights?"
        ),
        expected_answer=(
            "All edge weights must be non-negative; Bellman-Ford handles negative weights."
        ),
        rubric=[
            RubricCriterion(criterion="States that all edge weights must be non-negative", points=2),
            RubricCriterion(criterion="Names Bellman-Ford for negative edge weights", points=1),
        ],
        citations=[CIT_DIJKSTRA, CIT_BELLMAN],
    ),
]


def _is_wrong_merge_answer(user: str) -> bool:
    low = user.lower()
    return "o(n^2)" in low or "compares every pair" in low or "any weights work" in low


def _is_wrong_dijkstra_answer(user: str) -> bool:
    low = user.lower()
    return "any edge weights" in low or "including negative" in low or "any weights work" in low


def _parse_question(user: str) -> dict[str, Any]:
    match = re.search(r"QUESTION: (\{.*?\})\nSTUDENT ANSWER:", user, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return {}


class DemoLLM(FakeLLMProvider):
    """Deterministic provider that answers the demo course workflows."""

    def generate_structured(
        self,
        purpose: str,
        system: str,
        user: str,
        schema_model: type[BaseModel],
        temperature: float = 0.2,
        max_output_tokens: Optional[int] = None,
    ) -> LLMResult[BaseModel]:
        parsed = self._respond(purpose, system, user, schema_model)
        self._call_count += 1
        self._calls.append(
            {"purpose": purpose, "system": system, "user": user, "schema": schema_model}
        )
        self._local.meta = {
            "model": "demo-deterministic",
            "provider": "fake",
            "fallback_used": False,
        }
        self._local.models_used = ["demo-deterministic"]
        return LLMResult(
            parsed=parsed,
            latency_ms=5.0,
            model="demo-deterministic",
            provider="fake",
            usage=LLMUsage(prompt_tokens=0, completion_tokens=0, total_tokens=0),
        )

    def _respond(
        self,
        purpose: str,
        system: str,
        user: str,
        schema_model: type[BaseModel],
    ) -> BaseModel:
        if schema_model is GroundedAnswer:
            if "merge sort" in user.lower():
                return MERGE_ANSWER
            return GroundedAnswer(
                answerable=True,
                answer=(
                    "The notes cover asymptotic analysis, sorting, binary search trees, "
                    "and graph algorithms."
                ),
                citations=[CIT_SORTING],
                claims=[
                    AnswerClaim(
                        claim="The notes cover asymptotic analysis, sorting, and graph algorithms.",
                        citation_indexes=[0],
                    )
                ],
            )

        if schema_model is JudgeVerdict:
            if "CLAIM:" in user:
                return JudgeVerdict(
                    verdict="unsupported",
                    issues=[
                        "The cited quote states that Dijkstra's algorithm requires all edge "
                        "weights to be non-negative, which contradicts the claim that it "
                        "remains correct with negative edge weights."
                    ],
                )
            if "STUDENT ANSWER:" in user:
                if _is_wrong_merge_answer(user) or _is_wrong_dijkstra_answer(user):
                    return JudgeVerdict(
                        verdict="unsupported",
                        issues=[
                            "The student's answer contradicts the cited source and does not "
                            "satisfy the rubric."
                        ],
                    )
            return JudgeVerdict(verdict="supported", issues=[])

        if schema_model is BatchJudgeVerdict:
            payload = user.split("QUESTIONS:\n", 1)[-1]
            indexes = sorted({int(m) for m in re.findall(r'"index":\s*(\d+)', payload)})
            if not indexes:
                indexes = [0]
            return BatchJudgeVerdict(
                verdicts=[
                    BatchJudgeItem(index=i, verdict="supported", issues=[]) for i in indexes
                ]
            )

        if schema_model is QuestionBatch:
            count_match = re.search(r"COUNT:\s*(\d+)", user)
            count = int(count_match.group(1)) if count_match else 2
            return QuestionBatch(questions=QUIZ_QUESTIONS[: max(2, min(count, len(QUIZ_QUESTIONS)))])

        if schema_model is QuestionRepair:
            return QuestionRepair(question=QUIZ_QUESTIONS[0])

        if schema_model is GradeDraft:
            question = _parse_question(user)
            rubric = [
                RubricCriterion(**row) for row in question.get("rubric", [])
            ] or [RubricCriterion(criterion="States the key idea", points=3)]
            citations = [
                Citation(**row) for row in question.get("citations", [])
            ] or [CIT_SORTING]
            prompt = str(question.get("prompt", "")).lower()
            wrong = (
                _is_wrong_merge_answer(user)
                if "merge sort" in prompt
                else _is_wrong_dijkstra_answer(user)
            )
            if wrong:
                if "merge sort" in prompt:
                    feedback = (
                        "Your answer is not supported by the notes: merge sort runs in "
                        "Theta(n log n), not O(n^2), because its recurrence is "
                        "T(n) = 2T(n/2) + Theta(n)."
                    )
                    missing = [
                        "States Theta(n log n) as the worst-case time complexity.",
                        "Explains the recurrence or the Master Theorem.",
                    ]
                else:
                    feedback = (
                        "Your answer is not supported by the notes: Dijkstra's algorithm "
                        "requires all edge weights to be non-negative, and Bellman-Ford is "
                        "needed when negative weights are allowed."
                    )
                    missing = [
                        "States that all edge weights must be non-negative.",
                        "Names Bellman-Ford as the alternative for negative weights.",
                    ]
                return GradeDraft(
                    rubric_results=[
                        RubricResult(
                            criterion_index=i,
                            points=0,
                            explanation="The answer does not satisfy this criterion.",
                        )
                        for i in range(len(rubric))
                    ],
                    awarded_points=0,
                    feedback=feedback,
                    missing_points=missing,
                    citations=citations,
                )
            return GradeDraft(
                rubric_results=[
                    RubricResult(
                        criterion_index=i,
                        points=int(criterion.points),
                        explanation="The answer satisfies this criterion.",
                    )
                    for i, criterion in enumerate(rubric)
                ],
                awarded_points=sum(int(c.points) for c in rubric),
                feedback="Correct: the answer matches the rubric and the cited notes.",
                missing_points=[],
                citations=citations,
            )

        if schema_model is UploadOverview:
            return UploadOverview(
                summary="This course covers core algorithms and data structures from the uploaded notes.",
                citations=[CIT_SORTING],
                topics=["Algorithms", "Data Structures"],
            )

        raise ValueError(f"DemoLLM has no response for {schema_model.__name__} ({purpose})")


def main() -> None:
    import os

    import uvicorn

    import app.main as main_module
    from app.services import Service

    settings = main_module.settings
    main_module.app.state.service = Service(settings, llm=DemoLLM())
    port = int(os.environ.get("PORT", "8123"))
    uvicorn.run(main_module.app, host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    main()
