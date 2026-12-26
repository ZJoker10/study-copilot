"""Deterministic Planner agent: schedule allocation, diff, and transactional replan."""

import json
from datetime import date, timedelta
from typing import Any

from app.db import Database


def _days_until(exam_date: str | None, today: date) -> int:
    if not exam_date:
        return 10
    try:
        target = date.fromisoformat(str(exam_date)[:10])
    except ValueError:
        return 10
    return max(1, min(14, (target - today).days + 1))


DAILY_STUDY_MINUTES = 60
MIN_TOPIC_MINUTES = 5


def _daily_minutes(topics: list[dict[str, Any]]) -> dict[int, int]:
    """Largest-remainder allocation of one day's minutes, weighted by weakness.

    Every day sums to DAILY_STUDY_MINUTES. Topics get at least MIN_TOPIC_MINUTES
    when there are few enough topics to fit the budget, and leftover minutes are
    handed out in 1-minute units using largest remainders (ties by weight, then
    topic order) so the allocation stays deterministic and fine-grained enough
    for quiz evidence to shift minutes between topics.
    """
    if not topics:
        return {}
    weights = []
    for t in topics:
        attempts = int(t["attempts"])
        earned = int(t["points_earned"])
        possible = int(t["points_possible"])
        mastery = (earned / possible) if possible > 0 else 0.5
        weakness = 1.0 + 2.0 * (1.0 - mastery)
        if attempts == 0:
            weakness += 0.25
        weights.append(max(0.5, weakness))
    n = len(topics)
    base = MIN_TOPIC_MINUTES if n * MIN_TOPIC_MINUTES <= DAILY_STUDY_MINUTES else 0
    remaining_budget = DAILY_STUDY_MINUTES - base * n
    total_weight = sum(weights) or 1.0
    exact = [remaining_budget * w / total_weight for w in weights]
    floors = [int(v) for v in exact]
    leftover = remaining_budget - sum(floors)
    order = sorted(
        range(n),
        key=lambda i: (exact[i] - floors[i], weights[i], -i),
        reverse=True,
    )
    for i in order[:leftover]:
        floors[i] += 1
    return {int(t["id"]): base + floors[i] for i, t in enumerate(topics)}


def build_schedule(
    db: Database,
    course_id: int,
    exam_date: str | None,
    today: date | None = None,
    *,
    conn: Any = None,
) -> dict[str, Any]:
    """Build a deterministic day-by-day study schedule.

    Pass an existing ``conn`` to read uncommitted mastery rows inside the
    caller's transaction (used to commit a grade and its replan atomically).
    """
    today = today or date.today()
    days = _days_until(exam_date, today)
    owns_conn = conn is None
    if owns_conn:
        conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT t.id, t.name, t.position, "
            "COALESCE(m.attempts, 0) AS attempts, "
            "COALESCE(m.points_earned, 0) AS points_earned, "
            "COALESCE(m.points_possible, 0) AS points_possible "
            "FROM topics t LEFT JOIN mastery m "
            "ON m.course_id = t.course_id AND m.topic = t.id "
            "WHERE t.course_id = ? ORDER BY t.position",
            (course_id,),
        ).fetchall()
    finally:
        if owns_conn:
            conn.close()
    topics = [dict(r) for r in rows]
    per_day_minutes = _daily_minutes(topics)
    # Weakest topics first (lowest mastery), then by position
    ordered = sorted(
        topics,
        key=lambda t: (
            (t["points_earned"] / t["points_possible"]) if t["points_possible"] else 0.5,
            t["position"],
        ),
    )
    schedule = []
    for day_idx in range(days):
        day_items = []
        for topic in ordered:
            minutes = per_day_minutes[topic["id"]]
            if minutes > 0:
                day_items.append({"topic": topic["name"], "minutes": minutes})
        schedule.append(
            {
                "day": day_idx + 1,
                "date": (today + timedelta(days=day_idx)).isoformat(),
                "items": day_items,
            }
        )
    weak = [t["name"] for t in ordered if t["points_possible"] > 0 and t["points_earned"] / t["points_possible"] < 0.7]
    daily_total = sum(per_day_minutes.values())
    summary = (
        f"{days}-day plan, {daily_total} min/day; "
        + (f"extra time on: {', '.join(weak)}." if weak else "balanced across all topics.")
    )
    return {
        "days": days,
        "exam_date": exam_date,
        "daily_minutes": daily_total,
        "schedule": schedule,
        "summary": summary,
    }


def plan_diff(
    previous: dict[str, Any] | None, current: dict[str, Any], trigger: str | None = None
) -> dict[str, Any]:
    """Return a deterministic diff and human-readable reason text."""
    if previous is None:
        return {
            "changes": [{"type": "created", "detail": current["summary"]}],
            "reason_text": "Initial study plan generated from course topics and exam date.",
        }
    prev_minutes: dict[str, int] = {}
    curr_minutes: dict[str, int] = {}
    for day in previous.get("schedule", []):
        for item in day.get("items", []):
            prev_minutes[item["topic"]] = prev_minutes.get(item["topic"], 0) + item["minutes"]
    for day in current.get("schedule", []):
        for item in day.get("items", []):
            curr_minutes[item["topic"]] = curr_minutes.get(item["topic"], 0) + item["minutes"]
    changes = []
    for topic in sorted(set(prev_minutes) | set(curr_minutes)):
        delta = curr_minutes.get(topic, 0) - prev_minutes.get(topic, 0)
        if delta:
            changes.append({"type": "minutes_changed", "topic": topic, "delta_minutes": delta})
    if previous.get("exam_date") != current.get("exam_date"):
        changes.append({"type": "exam_date_changed", "exam_date": current.get("exam_date")})
    moved = ", ".join(
        f"{c['topic']} {c['delta_minutes']:+d} min" for c in changes if "topic" in c
    ) or "no minute changes"
    if trigger == "upload":
        reason = f"Plan updated after new course material was uploaded; {moved}."
    else:
        reason = f"Plan updated from new quiz mastery evidence; {moved}."
    return {"changes": changes, "reason_text": reason}


def replan(
    db: Database,
    course_id: int,
    trigger: str,
    exam_date: str | None = None,
    quiz_id: int | None = None,
    *,
    conn: Any = None,
) -> dict[str, Any]:
    """Create a new plan version and record the why-changed entry.

    When ``conn`` is supplied the caller owns the surrounding transaction: the
    schedule is built and both rows are inserted on that same connection, with
    no nested BEGIN/COMMIT/CLOSE. Otherwise this function opens its own
    ``BEGIN IMMEDIATE`` transaction and commits atomically.
    """
    owns_conn = conn is None
    if owns_conn:
        conn = db.connect()
        conn.execute("BEGIN IMMEDIATE")
    try:
        course = conn.execute("SELECT exam_date FROM courses WHERE id = ?", (course_id,)).fetchone()
        effective_exam = exam_date or (course["exam_date"] if course else None)
        prev = conn.execute(
            "SELECT id, version, exam_date, schedule_json, summary FROM plan_versions "
            "WHERE course_id = ? ORDER BY id DESC LIMIT 1",
            (course_id,),
        ).fetchone()
        previous_plan = (
            {
                "exam_date": prev["exam_date"],
                "schedule": json.loads(prev["schedule_json"] or "[]"),
                "summary": prev["summary"],
            }
            if prev
            else None
        )
        current = build_schedule(db, course_id, effective_exam, conn=conn)
        diff = plan_diff(previous_plan, current, trigger)
        version = (int(prev["version"]) + 1) if prev and prev["version"].isdigit() else 1
        now = db.utcnow()
        cur = conn.execute(
            "INSERT INTO plan_versions (course_id, version, exam_date, schedule_json, summary, trigger, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                course_id,
                str(version),
                effective_exam,
                json.dumps(current["schedule"]),
                current["summary"],
                trigger,
                now,
            ),
        )
        new_version_id = cur.lastrowid
        conn.execute(
            "INSERT INTO plan_changes (course_id, from_version, to_version, trigger, quiz_id, changes_json, reason_text, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                course_id,
                prev["id"] if prev else None,
                str(version),
                trigger,
                quiz_id,
                json.dumps(diff["changes"]),
                diff["reason_text"],
                now,
            ),
        )
        if owns_conn:
            conn.commit()
        return {
            "version": version,
            "plan_version_id": new_version_id,
            "exam_date": effective_exam,
            "daily_minutes": current["daily_minutes"],
            "schedule": current["schedule"],
            "summary": current["summary"],
            "changes": diff["changes"],
            "reason_text": diff["reason_text"],
        }
    except Exception:
        if owns_conn:
            conn.rollback()
        raise
    finally:
        if owns_conn:
            conn.close()
