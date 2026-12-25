# Study Copilot — Deterministic Evaluation Report

- Suite: `study-copilot-deterministic-evaluation` (schema v1)
- Provider: FakeLLMProvider (offline synthetic; not live-model accuracy)
- How to reproduce: `python -m tests.evaluation.run_evaluation`

> These results come from an offline, synthetic `FakeLLMProvider` queue against
> the demo course and deterministic guardrails. They are regression/invariant
> measurements, **not** live Groq/Gemini accuracy or benchmark numbers.

## Summary

- Scenarios: **8**
- Deterministic checks passed: **36 / 36** (100.0%)

## Scenario results

| Scenario | Checks | Passed | Metrics |
|---|---:|---:|---|
| Unsupported answers are withheld fail-closed (`unsupported_answer_withholding`) | 4 | 4 | fabricated_answers_withheld=1, fabricated_answers_tested=1, judge_calls_on_deterministic_reject=0 |
| Deterministic quote-on-page and course-scope checks (`citation_tamper_rejection`) | 5 | 5 | tampered_citations_rejected=2, tampered_citations_tested=2, valid_citations_accepted=1, valid_citations_tested=1, cross_course_citations_rejected=1, cross_course_citations_tested=1 |
| Bounded one-repair policy recovers or withholds (`repair_recovery_and_limit`) | 4 | 4 | repair_recoveries=1, repair_recovery_cases=1, repair_limit_enforced=1, repair_limit_cases=1 |
| Quiz drafts are deterministically filtered, each rejected draft repaired once, or withheld (`quiz_rejection`) | 4 | 4 | bad_drafts_rejected=1, bad_drafts_tested=1, below_minimum_quizzes_withheld=1, below_minimum_quizzes_tested=1 |
| Fail-closed grading with rubric arithmetic and plan-change traceability (`grade_traceability`) | 5 | 5 | invalid_arithmetic_grades_rejected=1, invalid_arithmetic_grades_tested=1, rejected_grades_without_plan_change=1, rejected_grades_tested=2 |
| Planner daily budget sums exactly to 60 minutes and is deterministic (`planner_budget_invariants`) | 8 | 8 | budget_configurations_verified=6, budget_configurations_tested=6, clamp_cases_verified=2, clamp_cases_tested=2 |
| Workspace data access is isolated for state, pages, and runs (`workspace_isolation`) | 3 | 3 | isolation_checks_passed=3, isolation_checks_tested=3 |
| Demo cache reuse avoids repeated model calls (`demo_cache`) | 3 | 3 | llm_calls_first_ask=2, llm_calls_cached_ask=0, cache_hits=1, cache_tests=1 |

## Check details

### Unsupported answers are withheld fail-closed

- [x] `fabricated_quote_is_withheld` — withheld=True reason=verification_failed
- [x] `judge_is_not_called_on_deterministic_reject` — verify_calls=0 kinds=['run_started', 'retrieval', 'draft', 'verify', 'repair', 'verify', 'withheld', 'model', 'run_finished']
- [x] `model_declared_not_answerable_is_withheld` — withheld=True reason=not_answerable
- [x] `not_answerable_never_reaches_verifier` — actions=['run_started', 'fts5_search', 'draft_answer', 'withhold_answer', 'model_used', 'run_finished']

### Deterministic quote-on-page and course-scope checks

- [x] `verbatim_quote_on_cited_page_is_accepted` — issues=[]
- [x] `tampered_quote_is_rejected` — issues=['Quote not found verbatim on Lecture 4 page 4.']
- [x] `quote_on_wrong_page_is_rejected` — issues=['Quote not found verbatim on Lecture 4 page 3.']
- [x] `empty_quote_is_rejected` — issues=['Quote not found verbatim on Lecture 4 page 4.']
- [x] `cross_course_citation_is_rejected_without_leaking_doc_id` — issues=['Cited source is not part of this course (page 4).']

### Bounded one-repair policy recovers or withholds

- [x] `single_repair_recovers_verified_answer` — answerable=True withheld=False
- [x] `recovery_trace_records_attempt_1_repaired_and_attempt_2_verified` — verify=[(1, 'rejected'), (2, 'ok')] repairs=1 judge_calls=1
- [x] `second_rejection_withholds_answer` — withheld=True reason=verification_failed
- [x] `repair_limit_is_one_round` — repairs=1 verify=[(1, 'rejected'), (2, 'rejected')] judge_calls=0

### Quiz drafts are deterministically filtered, each rejected draft repaired once, or withheld

- [x] `bad_draft_is_dropped_and_verified_quiz_succeeds` — dropped=1 questions=2
- [x] `batch_judge_only_sees_deterministically_valid_drafts` — verify_calls=1
- [x] `quiz_below_minimum_is_withheld_with_quiet_verifier` — error_code=QUIET_VERIFIER
- [x] `withheld_quiz_trace_records_withheld_event_and_repair` — purposes=['quiz_draft', 'quiz_repair', 'quiz_repair']

### Fail-closed grading with rubric arithmetic and plan-change traceability

- [x] `arithmetic_mismatch_is_rejected` — saved=False issues=['awarded_points 5 != rubric sum 3.', 'awarded_points exceeds rubric maximum.']
- [x] `arithmetic_reject_skips_judge_and_keeps_plan_and_answers_unchanged` — calls=['grade', 'grade_repair'] plan_unchanged=True
- [x] `judge_reject_after_one_repair_withholds_grade` — saved=False verification={'attempts': 2, 'judge_called': True, 'verdict': 'unsupported', 'issues': ['Judge says unsupported.'], 'judge_issues': ['Judge says unsupported.'], 'rubric_checks': [{'criterion_index': 0, 'criterion': 'States the key condition', 'points': 3, 'max_points': 3, 'explanation': 'Correct', 'in_range': True, 'duplicate': False}], 'arithmetic': {'awarded_points': 3, 'rubric_sum': 3, 'rubric_max': 3, 'arithmetic_matches': True}}
- [x] `rejected_grade_does_not_mutate_mastery_plan_or_answers` — plan advanced once from the later verified grade only
- [x] `verified_grade_is_saved_and_replans` — saved=True plan_version=2

### Planner daily budget sums exactly to 60 minutes and is deterministic

- [x] `daily_budget_exact_for_1_topics` — days=10 daily=[60] summary=10-day plan, 60 min/day; balanced across all topics.
- [x] `daily_budget_exact_for_2_topics` — days=10 daily=[60] summary=10-day plan, 60 min/day; extra time on: Eval Topic 2-0.
- [x] `daily_budget_exact_for_5_topics` — days=10 daily=[60] summary=10-day plan, 60 min/day; balanced across all topics.
- [x] `daily_budget_exact_for_10_topics` — days=10 daily=[60] summary=10-day plan, 60 min/day; balanced across all topics.
- [x] `daily_budget_exact_for_14_topics` — days=10 daily=[60] summary=10-day plan, 60 min/day; balanced across all topics.
- [x] `weaker_topic_receives_more_minutes` — minutes={'Eval Topic 2-0': 43, 'Eval Topic 2-1': 17}
- [x] `exam_today_clamps_to_1_day` — days=1
- [x] `far_exam_clamps_to_14_days` — days=14

### Workspace data access is isolated for state, pages, and runs

- [x] `empty_workspace_cannot_see_another_workspaces_course` — a_empty=False b_empty=True
- [x] `cross_workspace_page_read_is_404` — blocked=True
- [x] `cross_workspace_run_read_is_404_but_owner_can_read` — blocked=True owner=True

### Demo cache reuse avoids repeated model calls

- [x] `first_demo_ask_runs_draft_and_judge` — cached=False calls=2
- [x] `repeated_demo_ask_is_served_from_cache_with_zero_llm_calls` — cached=True calls=2
- [x] `cache_hit_does_not_create_a_new_run` — runs_first=1 runs_second=1
