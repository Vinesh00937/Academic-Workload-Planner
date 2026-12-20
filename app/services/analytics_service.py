"""FR-07: progress analytics, always derived from the supplied tasks. Pure function."""
from __future__ import annotations

from datetime import date, timedelta

from app.models.domain import TaskItem


def compute_progress(tasks: list[TaskItem], today: date) -> dict:
    total = len(tasks)
    done = [t for t in tasks if t.status == "Done"]
    pending = [t for t in tasks if t.status != "Done"]
    overdue = [t for t in pending if t.due < today]
    in_progress = [t for t in tasks if t.status == "In Progress"]
    remaining_hours = round(sum(t.remaining for t in pending), 2)
    total_effort = sum(t.effort for t in tasks)
    done_effort = sum(t.effort for t in done) + sum(min(t.hours_done, t.effort) for t in pending)
    week_end = today + timedelta(days=7)
    courses: dict[int, dict] = {}
    for t in tasks:
        c = courses.setdefault(t.course_id, {"course_id": t.course_id, "course": t.course_name,
                                             "total": 0, "completed": 0, "overdue": 0, "remaining_hours": 0.0})
        c["total"] += 1
        if t.status == "Done":
            c["completed"] += 1
        else:
            c["remaining_hours"] = round(c["remaining_hours"] + t.remaining, 2)
            if t.due < today:
                c["overdue"] += 1
    for c in courses.values():
        c["completion_pct"] = round(100.0 * c["completed"] / c["total"], 1) if c["total"] else 0.0
    return {
        "total_tasks": total,
        "completed_tasks": len(done),
        "pending_tasks": len(pending),
        "in_progress_tasks": len(in_progress),
        "overdue_tasks": len(overdue),
        "due_next_7_days": sum(1 for t in pending if today <= t.due <= week_end),
        "remaining_workload_hours": remaining_hours,
        "completion_pct": round(100.0 * len(done) / total, 1) if total else 0.0,
        "effort_completion_pct": round(100.0 * done_effort / total_effort, 1) if total_effort else 0.0,
        "by_course": sorted(courses.values(), key=lambda c: c["course"]),
    }
