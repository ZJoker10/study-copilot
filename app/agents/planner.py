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


def _allocated_minutes(topics: list[dict[str, Any]], days: int) -> dict[int, int]:
    """Largest-remainder allocation of daily study minutes, weighted by weakness."""
    daily_total = 60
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
    total_weight = sum(weights) or 1.0
    budget = daily_total * days
    exact = [budget * w / total_weight for w in weights]
    floors = [int(v) for v in exact]
    remaining = budget - sum(floors)
    order = sorted(range(len(weights)), key=lambda i: exact[i] - floors[i], reverse=True)
    for i in order[:remaining]:
        floors[i] += 1
    return {int(t["id"]): floors[i] for i, t in enumerate(topics)}


def build_schedule(
    db: Database, course_id: int, exam_date: str | None, today: date | None = None
) -> dict[str, Any]:
    """Build a deterministic day-by-day study schedule."""
    today = today or date.today()
    days = _days_until(exam_date, today)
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
        conn.close()
    topics = [dict(r) for r in rows]
    minutes = _allocated_minutes(topics, days)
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
            per_day = max(5, round(minutes[topic["id"]] / days / 5) * 5)
            day_items.append({"topic": topic["name"], "minutes": per_day})
        schedule.append(
            {
                "day": day_idx + 1,
                "date": (today + timedelta(days=day_idx)).isoformat(),
                "items": day_items,
            }
        )
    weak = [t["name"] for t in ordered if t["points_possible"] > 0 and t["points_earned"] / t["points_possible"] < 0.7]
    summary = (
        f"{days}-day plan; "
        + (f"extra time on: {', '.join(weak)}." if weak else "balanced across all topics.")
    )
    return {"days": days, "exam_date": exam_date, "schedule": schedule, "summary": summary}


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
) -> dict[str, Any]:
    """Transactionally create a new plan version and record the why-changed entry."""
    conn = db.connect()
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
        current = build_schedule(db, course_id, effective_exam)
        diff = plan_diff(previous_plan, current, trigger)
        version = (int(prev["version"]) + 1) if prev and prev["version"].isdigit() else 1
        now = db.utcnow()
        conn.execute("BEGIN IMMEDIATE")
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
        conn.commit()
        return {
            "version": version,
            "plan_version_id": new_version_id,
            "exam_date": effective_exam,
            "schedule": current["schedule"],
            "summary": current["summary"],
            "changes": diff["changes"],
            "reason_text": diff["reason_text"],
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
