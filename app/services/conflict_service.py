"""FR-04: deadline and conflict detection. Pure function, no I/O."""
from __future__ import annotations

from datetime import date, timedelta

from app.core import config as cfg
from app.models.domain import EPS, TaskItem
from app.services.workload_service import AvailabilityProfile, daily_load, daterange

LOOKAHEAD_DAYS = 21


def _c(kind, severity, message, suggestion, task_ids=None, day=None) -> dict:
    return {"type": kind, "severity": severity, "message": message, "suggestion": suggestion,
            "task_ids": task_ids or [], "date": day.isoformat() if day else None}


def detect_conflicts(tasks: list[TaskItem], edges: list[tuple[int, int]], profile: AvailabilityProfile,
                     today: date) -> list[dict]:
    open_tasks = [t for t in tasks if t.status != "Done" and t.remaining > EPS]
    by_id = {t.id: t for t in open_tasks}
    found: list[dict] = []

    # 1. Overdue tasks
    for t in open_tasks:
        if t.due < today:
            found.append(_c("OVERDUE", "high",
                            f"'{t.title}' ({t.course_name}) was due on {t.due.isoformat()}.",
                            "Finish it as soon as possible or move its deadline.", [t.id], t.due))

    # 2. Overloaded days (even-spread workload > capacity)
    end = today + timedelta(days=LOOKAHEAD_DAYS - 1)
    load = daily_load(open_tasks, today, today, end)
    for d in daterange(today, end):
        cap = profile.capacity_on(d)
        if load[d] > cap + 1e-6:
            found.append(_c("OVERLOADED_DAY", "high" if load[d] > cap * 1.5 else "medium",
                            f"{d.strftime('%a %d %b')}: {load[d]:.1f}h of work is needed but only {cap:.1f}h is available.",
                            "Add study hours for this day or start some tasks earlier.", None, d))

    # 3. Insufficient preparation time (per task)
    for t in open_tasks:
        if t.due < today:
            continue
        avail = profile.total(today, t.due)
        if t.remaining > avail + 1e-6:
            found.append(_c("INSUFFICIENT_TIME", "high",
                            f"'{t.title}' needs {t.remaining:.1f}h but only {avail:.1f}h of study time remains before {t.due.isoformat()}.",
                            "Increase availability, reduce scope or negotiate the deadline.", [t.id], t.due))

    # 4. Overloaded periods (cumulative demand by deadline vs capacity)
    previous_shortfall = 0.0
    for due in sorted({t.due for t in open_tasks if t.due >= today}):
        demand = sum(t.remaining for t in open_tasks if today <= t.due <= due)
        cap = profile.total(today, due)
        shortfall = demand - cap
        if shortfall > 1e-6 and shortfall > previous_shortfall + 1e-6:
            found.append(_c("OVERLOADED_PERIOD", "high",
                            f"Up to {due.isoformat()} you have {demand:.1f}h of work due but only {cap:.1f}h available (short by {shortfall:.1f}h).",
                            "Reprioritise, add availability, or ask for an extension on the least important task.",
                            [t.id for t in open_tasks if today <= t.due <= due], due))
        previous_shortfall = max(shortfall, 0.0)

    # 5. Deadlines clustered together
    dated = sorted((t for t in open_tasks if t.due >= today), key=lambda t: (t.due, t.id))
    window = cfg.CLUSTER_WINDOW_HOURS / 24.0
    i = 0
    while i < len(dated):
        j = i
        while j + 1 < len(dated) and (dated[j + 1].due - dated[i].due).days <= window:
            j += 1
        if j - i + 1 >= cfg.CLUSTER_MIN_TASKS:
            group = dated[i:j + 1]
            found.append(_c("CLUSTERED_DEADLINES", "medium",
                            f"{len(group)} tasks are due between {group[0].due.isoformat()} and {group[-1].due.isoformat()}: "
                            + ", ".join(f"'{t.title}'" for t in group) + ".",
                            "Start the larger tasks earlier to avoid a last-minute pile-up.",
                            [t.id for t in group], group[0].due))
            i = j + 1
        else:
            i += 1

    # 6. Dependency cannot be completed before the dependent's deadline
    for task_id, prereq_id in edges:
        t, p = by_id.get(task_id), by_id.get(prereq_id)
        if not t or not p:
            continue
        if p.due > t.due:
            found.append(_c("DEPENDENCY_DEADLINE", "high",
                            f"'{p.title}' (due {p.due.isoformat()}) is a prerequisite of '{t.title}' (due {t.due.isoformat()}), so it finishes too late.",
                            "Move the prerequisite's deadline earlier or remove the dependency.", [t.id, p.id], t.due))
        elif t.due >= today:
            avail = profile.total(today, t.due)
            if p.remaining + t.remaining > avail + 1e-6:
                found.append(_c("DEPENDENCY_DEADLINE", "high",
                                f"'{p.title}' must be finished before '{t.title}', but both need {p.remaining + t.remaining:.1f}h and only {avail:.1f}h is available before {t.due.isoformat()}.",
                                "Free up study time or reduce the effort of one of the two tasks.", [t.id, p.id], t.due))
    order = {"high": 0, "medium": 1, "low": 2}
    found.sort(key=lambda c: (order[c["severity"]], c["date"] or "9999"))
    return found
