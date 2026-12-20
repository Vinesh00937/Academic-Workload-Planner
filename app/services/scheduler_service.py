"""FR-05: study schedule generation. Pure function, no I/O.

Heuristic: "Priority-first, deadline-aware greedy fill"
 1. Only unfinished tasks with remaining effort are considered.
 2. Days are filled in chronological order, from today to the latest deadline.
 3. For every free slot the eligible task with the highest SAPI score is chosen
    (ties: earliest deadline, then lowest id). Eligible = not past its due date,
    all prerequisites finished (or fully scheduled earlier in the plan), and the
    optional per-course daily limit not reached.
 4. Work is cut into sessions no longer than the preferred session length.
 5. A day is never filled beyond its capacity and a task never receives more than
    its remaining effort.
 6. Whatever cannot be placed is reported in 'unschedulable' with a reason.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from app.core import config as cfg
from app.models.domain import EPS, TaskItem
from app.services.priority_service import blocked_counts, calculate_sapi
from app.services.workload_service import AvailabilityProfile, daterange


def generate_schedule(tasks: list[TaskItem], edges: list[tuple[int, int]], profile: AvailabilityProfile,
                      today: date, session_hours: float = cfg.DEFAULT_SESSION_HOURS,
                      max_course_hours_per_day: float | None = None,
                      horizon_days: int = cfg.SCHEDULE_MAX_HORIZON_DAYS) -> dict:
    if session_hours <= 0:
        raise ValueError("Session length must be greater than zero.")
    if max_course_hours_per_day is not None and max_course_hours_per_day <= 0:
        raise ValueError("Maximum hours per course per day must be greater than zero.")

    active = {t.id: t for t in tasks if t.status != "Done" and t.remaining > EPS}
    remaining = {tid: t.remaining for tid, t in active.items()}
    prereqs: dict[int, list[int]] = defaultdict(list)
    for task_id, prereq_id in edges:
        prereqs[task_id].append(prereq_id)
    blocked = blocked_counts(edges, set(active))
    avg_capacity = profile.average(today)

    reasons: dict[int, str] = {}
    for t in active.values():
        if t.due < today:
            reasons[t.id] = f"Already overdue (due {t.due.isoformat()}); it cannot be placed before its deadline."

    def finished(pid: int) -> bool:
        return pid not in active or remaining[pid] <= EPS

    allocations: list[dict] = []
    daily: list[dict] = []
    if active:
        last_day = min(max(t.due for t in active.values()), today + timedelta(days=horizon_days))
    else:
        last_day = today - timedelta(days=1)

    for day in daterange(today, last_day):
        capacity = profile.capacity_on(day)
        left = capacity
        course_used: dict[int, float] = defaultdict(float)
        planned = 0.0
        while left > EPS:
            eligible = []
            for tid, t in active.items():
                if tid in reasons or remaining[tid] <= EPS or t.due < day:
                    continue
                if not all(finished(p) for p in prereqs.get(tid, [])):
                    continue
                if max_course_hours_per_day is not None and \
                        course_used[t.course_id] >= max_course_hours_per_day - EPS:
                    continue
                score = calculate_sapi(t.due, day, t.importance, remaining[tid], avg_capacity,
                                       blocked.get(tid, 0), t.status)
                eligible.append((-score, t.due, tid))
            if not eligible:
                break
            _, _, tid = min(eligible)
            t = active[tid]
            chunk = min(session_hours, remaining[tid], left)
            if max_course_hours_per_day is not None:
                chunk = min(chunk, max_course_hours_per_day - course_used[t.course_id])
            if chunk <= EPS:
                break
            chunk = round(chunk, 4)
            allocations.append({"date": day.isoformat(), "task_id": tid, "title": t.title,
                                "course": t.course_name, "hours": chunk})
            remaining[tid] -= chunk
            left -= chunk
            planned += chunk
            course_used[t.course_id] += chunk
        daily.append({"date": day.isoformat(), "capacity_hours": capacity, "planned_hours": round(planned, 2),
                      "utilization_pct": None if capacity <= 0 else round(100.0 * planned / capacity, 1)})

    unschedulable: list[dict] = []
    leftover = {tid for tid in active if remaining[tid] > EPS}
    for tid in sorted(leftover):
        t = active[tid]
        if tid in reasons:
            reason = reasons[tid]
        else:
            blockers = [active[p].title for p in prereqs.get(tid, []) if p in leftover]
            if blockers:
                reason = "Blocked because prerequisite(s) could not be fully scheduled: " + ", ".join(blockers) + "."
            else:
                reason = f"Short by {remaining[tid]:.1f}h of study time before its deadline ({t.due.isoformat()})."
        unschedulable.append({"task_id": tid, "title": t.title, "course": t.course_name,
                              "due_date": t.due.isoformat(), "unscheduled_hours": round(remaining[tid], 2),
                              "reason": reason})
    scheduled_total = round(sum(a["hours"] for a in allocations), 2)
    return {"allocations": allocations, "unschedulable": unschedulable, "daily": daily,
            "total_planned_hours": scheduled_total,
            "heuristic": "Priority-first, deadline-aware greedy fill (see SDS section 7)."}
