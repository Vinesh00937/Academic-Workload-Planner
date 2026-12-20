"""FR-01 / FR-06 and orchestration of the pure services. Enforces ownership on every call."""
from __future__ import annotations

import sqlite3
from datetime import date

from app.core import config as cfg
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.models.domain import TaskItem, task_from_row
from app.repositories import availability_repo, course_repo, task_repo, user_repo
from app.services import (analytics_service, conflict_service, dependency_service, priority_service,
                          scheduler_service, workload_service)
from app.services.workload_service import AvailabilityProfile


# ---------------- courses ----------------
def _clean_course(name: str, code: str) -> tuple[str, str]:
    name, code = (name or "").strip(), (code or "").strip().upper()
    if not name or len(name) > 100:
        raise ValidationFailed("Course name is required (max 100 characters).")
    if not code or len(code) > 20:
        raise ValidationFailed("Course code is required (max 20 characters).")
    return name, code


def create_course(conn, user_id: int, name: str, code: str):
    name, code = _clean_course(name, code)
    if course_repo.get_by_code(conn, user_id, code):
        raise Conflict(f"You already have a course with code {code}.")
    return course_repo.get(conn, user_id, course_repo.create(conn, user_id, name, code))


def get_course(conn, user_id: int, course_id: int):
    row = course_repo.get(conn, user_id, course_id)
    if not row:
        raise NotFound("Course not found.")
    return row


def update_course(conn, user_id: int, course_id: int, name: str, code: str):
    get_course(conn, user_id, course_id)
    name, code = _clean_course(name, code)
    other = course_repo.get_by_code(conn, user_id, code)
    if other and other["id"] != course_id:
        raise Conflict(f"You already have a course with code {code}.")
    course_repo.update(conn, user_id, course_id, name, code)
    return course_repo.get(conn, user_id, course_id)


def delete_course(conn, user_id: int, course_id: int) -> None:
    get_course(conn, user_id, course_id)
    course_repo.delete(conn, user_id, course_id)


# ---------------- tasks ----------------
def _parse_due(value) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValidationFailed("Due date must be a valid date (YYYY-MM-DD).")


def _validate_fields(title, importance, effort, hours_done=0.0, status="Todo") -> None:
    if not (title or "").strip() or len(title.strip()) > 150:
        raise ValidationFailed("Title is required (max 150 characters).")
    if isinstance(importance, bool) or not isinstance(importance, int) \
            or not cfg.IMPORTANCE_MIN <= importance <= cfg.IMPORTANCE_MAX:
        raise ValidationFailed("Importance must be a whole number from 1 to 5.")
    if effort is None or effort <= 0 or effort > cfg.MAX_EFFORT_HOURS:
        raise ValidationFailed(f"Estimated effort must be greater than 0 and at most {cfg.MAX_EFFORT_HOURS:g} hours.")
    if hours_done is None or hours_done < 0 or hours_done > effort:
        raise ValidationFailed("Hours done must be between 0 and the estimated effort.")
    if status not in ("Todo", "In Progress", "Done"):
        raise ValidationFailed("Status must be Todo, In Progress or Done.")


def _prereq_dicts(conn, user_id, task_id):
    return [dict(r) for r in task_repo.prerequisites_of(conn, user_id, task_id)]


def create_task(conn, user_id: int, course_id: int, title: str, due_date, importance: int,
                effort_hours: float, status: str = "Todo", hours_done: float = 0.0):
    get_course(conn, user_id, course_id)                    # ownership of the course
    due = _parse_due(due_date)
    _validate_fields(title, importance, effort_hours, hours_done, status)
    if status == "Done":
        hours_done = effort_hours
    task_id = task_repo.create(conn, user_id, course_id, title.strip(), due.isoformat(), importance,
                               float(effort_hours), status, float(hours_done))
    return get_task(conn, user_id, task_id)


def get_task(conn, user_id: int, task_id: int):
    row = task_repo.get(conn, user_id, task_id)
    if not row:
        raise NotFound("Task not found.")
    return row


def update_task(conn, user_id: int, task_id: int, **changes):
    current = get_task(conn, user_id, task_id)
    merged = {k: current[k] for k in ("course_id", "title", "due_date", "importance", "effort_hours",
                                      "hours_done", "status")}
    merged.update({k: v for k, v in changes.items() if v is not None})
    if merged["course_id"] != current["course_id"]:
        get_course(conn, user_id, merged["course_id"])
    merged["due_date"] = _parse_due(merged["due_date"]).isoformat()
    provided = {k for k, v in changes.items() if v is not None}
    if merged["status"] == "Done" and "hours_done" not in provided:
        merged["hours_done"] = merged["effort_hours"]
    elif "hours_done" not in provided:
        merged["hours_done"] = min(merged["hours_done"], merged["effort_hours"])
    _validate_fields(merged["title"], merged["importance"], merged["effort_hours"],
                     merged["hours_done"], merged["status"])
    merged["title"] = merged["title"].strip()
    try:
        if merged["status"] == "Done" and current["status"] != "Done":
            dependency_service.validate_completion(_prereq_dicts(conn, user_id, task_id))
        if current["status"] == "Done" and merged["status"] != "Done":
            dependency_service.validate_reopen([dict(r) for r in task_repo.dependents_of(conn, user_id, task_id)])
    except dependency_service.DependencyError as exc:
        raise Conflict(str(exc))
    task_repo.update(conn, user_id, task_id, **merged)
    return get_task(conn, user_id, task_id)


def delete_task(conn, user_id: int, task_id: int) -> None:
    get_task(conn, user_id, task_id)
    task_repo.delete(conn, user_id, task_id)


def add_dependency(conn, user_id: int, task_id: int, prerequisite_id: int) -> None:
    task = get_task(conn, user_id, task_id)
    prereq = get_task(conn, user_id, prerequisite_id)       # both must belong to the caller
    try:
        dependency_service.validate_new_dependency(task_id, prerequisite_id, task_repo.all_edges(conn, user_id))
    except dependency_service.DependencyError as exc:
        raise ValidationFailed(str(exc))
    if task["status"] == "Done" and prereq["status"] != "Done":
        raise Conflict("A completed task cannot depend on an unfinished task.")
    task_repo.add_edge(conn, task_id, prerequisite_id)


def remove_dependency(conn, user_id: int, task_id: int, prerequisite_id: int) -> None:
    get_task(conn, user_id, task_id)
    if not task_repo.remove_edge(conn, user_id, task_id, prerequisite_id):
        raise NotFound("Dependency not found.")


# ---------------- planning context ----------------
def load_context(conn: sqlite3.Connection, user_id: int):
    user = user_repo.get_by_id(conn, user_id)
    tasks = [task_from_row(r) for r in task_repo.list_for_user(conn, user_id)]
    edges = task_repo.all_edges(conn, user_id)
    profile = AvailabilityProfile(availability_repo.weekday_map(conn, user_id),
                                  availability_repo.date_map(conn, user_id))
    return user, tasks, edges, profile


def ranked_tasks(conn, user_id: int, today: date) -> list[dict]:
    _, tasks, edges, profile = load_context(conn, user_id)
    cap = profile.average(today)
    prereq_titles: dict[int, list[str]] = {}
    titles = {t.id: t for t in tasks}
    for tid, pid in edges:
        prereq_titles.setdefault(tid, []).append(titles[pid].title if pid in titles else "?")
    out = []
    for r in priority_service.rank_tasks(tasks, edges, today, cap):
        t: TaskItem = r["task"]
        incomplete = [titles[p].title for (tid, p) in edges if tid == t.id and p in titles and titles[p].status != "Done"]
        out.append({"id": t.id, "title": t.title, "course_id": t.course_id, "course": t.course_name,
                    "due_date": t.due.isoformat(), "importance": t.importance, "effort_hours": t.effort,
                    "hours_done": t.hours_done, "remaining_hours": round(t.remaining, 2), "status": t.status,
                    "priority_score": r["score"], "priority_label": r["label"],
                    "days_left": (t.due - today).days, "overdue": t.status != "Done" and t.due < today,
                    "blocked_by": incomplete})
    return out


def workload(conn, user_id: int, today: date, start: date, end: date) -> dict:
    _, tasks, _, profile = load_context(conn, user_id)
    if (end - start).days > 120:
        raise ValidationFailed("Please choose a period of at most 120 days.")
    try:
        return workload_service.workload_for_period(tasks, profile, today, start, end)
    except ValueError as exc:
        raise ValidationFailed(str(exc))


def conflicts(conn, user_id: int, today: date) -> list[dict]:
    _, tasks, edges, profile = load_context(conn, user_id)
    return conflict_service.detect_conflicts(tasks, edges, profile, today)


def analytics(conn, user_id: int, today: date) -> dict:
    _, tasks, _, _ = load_context(conn, user_id)
    return analytics_service.compute_progress(tasks, today)


def schedule(conn, user_id: int, today: date) -> dict:
    user, tasks, edges, profile = load_context(conn, user_id)
    try:
        return scheduler_service.generate_schedule(tasks, edges, profile, today, user["session_hours"],
                                                   user["max_course_hours_per_day"])
    except ValueError as exc:
        raise ValidationFailed(str(exc))


# ---------------- availability & preferences ----------------
def get_availability(conn, user_id: int) -> dict:
    user = user_repo.get_by_id(conn, user_id)
    wk = availability_repo.weekday_map(conn, user_id)
    return {"weekday": [{"weekday": i, "hours": wk.get(i, 0.0)} for i in range(7)],
            "dates": [{"day": d, "hours": h} for d, h in sorted(availability_repo.date_map(conn, user_id).items())],
            "session_hours": user["session_hours"],
            "max_course_hours_per_day": user["max_course_hours_per_day"]}


def _check_hours(hours) -> float:
    if hours is None or hours < 0 or hours > cfg.MAX_DAILY_HOURS:
        raise ValidationFailed(f"Study hours must be between 0 and {cfg.MAX_DAILY_HOURS:g}.")
    return float(hours)


def set_weekday_hours(conn, user_id: int, weekday: int, hours: float) -> None:
    if weekday not in range(7):
        raise ValidationFailed("Weekday must be 0 (Monday) to 6 (Sunday).")
    availability_repo.set_weekday(conn, user_id, weekday, _check_hours(hours))


def set_date_hours(conn, user_id: int, day, hours: float) -> None:
    availability_repo.set_date(conn, user_id, _parse_due(day).isoformat(), _check_hours(hours))


def clear_date_hours(conn, user_id: int, day) -> None:
    if not availability_repo.delete_date(conn, user_id, _parse_due(day).isoformat()):
        raise NotFound("No override exists for that date.")


def set_preferences(conn, user_id: int, session_hours: float, max_course_hours: float | None) -> None:
    if session_hours is None or not 0.25 <= session_hours <= 8:
        raise ValidationFailed("Session length must be between 0.25 and 8 hours.")
    if max_course_hours is not None and not 0.25 <= max_course_hours <= cfg.MAX_DAILY_HOURS:
        raise ValidationFailed("Max hours per course per day must be between 0.25 and 24.")
    user_repo.update_preferences(conn, user_id, session_hours, max_course_hours)
