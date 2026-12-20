"""FR-03: workload analysis. Pure functions, no I/O.

Workload model ("even-spread"): the remaining effort of every unfinished task is spread
evenly over the days from today up to (and including) its due date. Overdue tasks load today.
The daily load is compared with the user's available study hours for that day.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from app.core import config as cfg
from app.models.domain import EPS, TaskItem


@dataclass
class AvailabilityProfile:
    weekday: dict[int, float] = field(default_factory=dict)   # 0 = Monday
    dates: dict[str, float] = field(default_factory=dict)     # ISO date -> hours (override)

    def capacity_on(self, day: date) -> float:
        if day.isoformat() in self.dates:
            return float(self.dates[day.isoformat()])
        return float(self.weekday.get(day.weekday(), 0.0))

    def total(self, start: date, end: date) -> float:
        return sum(self.capacity_on(d) for d in daterange(start, end))

    def average(self, start: date, days: int = 7) -> float:
        """Average daily capacity (hours), floored at SAPI_MIN_CAPACITY for use in SAPI."""
        avg = self.total(start, start + timedelta(days=days - 1)) / days
        return max(avg, cfg.SAPI_MIN_CAPACITY)


def daterange(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def daily_load(tasks: list[TaskItem], today: date, start: date, end: date) -> dict[date, float]:
    load = {d: 0.0 for d in daterange(start, end)}
    for t in tasks:
        rem = t.remaining
        if rem <= EPS:
            continue
        last = max(t.due, today)
        n_days = (last - today).days + 1
        share = rem / n_days
        for d in daterange(max(today, start), min(last, end)):
            load[d] += share
    return load


def workload_for_period(tasks: list[TaskItem], profile: AvailabilityProfile, today: date,
                        start: date, end: date) -> dict:
    """Total estimated work vs available hours for [start, end]; flags overloaded days."""
    if end < start:
        raise ValueError("End date must not be before start date.")
    load = daily_load(tasks, today, start, end)
    days = []
    for d in daterange(start, end):
        cap = profile.capacity_on(d)
        hours = round(load[d], 2)
        days.append({
            "date": d.isoformat(), "workload_hours": hours, "capacity_hours": cap,
            "overloaded": hours > cap + 1e-6,
            "utilization_pct": None if cap <= 0 else round(100.0 * hours / cap, 1),
        })
    total = round(sum(x["workload_hours"] for x in days), 2)
    capacity = round(sum(x["capacity_hours"] for x in days), 2)
    due_hours = round(sum(t.remaining for t in tasks if start <= t.due <= end), 2)
    return {
        "start": start.isoformat(), "end": end.isoformat(),
        "total_workload_hours": total, "capacity_hours": capacity,
        "due_in_period_hours": due_hours,
        # a period is overloaded if its total exceeds capacity OR any single day does
        "overloaded": total > capacity + 1e-6 or any(x["overloaded"] for x in days),
        "utilization_pct": None if capacity <= 0 else round(100.0 * total / capacity, 1),
        "overloaded_days": [x["date"] for x in days if x["overloaded"]],
        "days": days,
    }
