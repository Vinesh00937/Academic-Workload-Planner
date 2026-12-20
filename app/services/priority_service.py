"""FR-02: Slack-Adjusted Priority Index (SAPI). Pure functions, no I/O.

SAPI = clamp(100 * U * W * F * B, 0, 100)
  R = E / C                      required days of work
  S = D - R                      slack (days left minus days required)
  U = 1 / (1 + exp(k * S))       urgency (sigmoid); overdue => 1.0
  W = a + b * I                  importance weight
  F = 1 + g * ln(1 + E)          effort factor (gentle early-start boost)
  B = 1 + d * min(blocked, cap)  dependency boost
"""
from __future__ import annotations

import math
from datetime import date

from app.core import config as cfg
from app.models.domain import TaskItem


def _validate(importance, effort, capacity) -> None:
    if isinstance(importance, bool) or not isinstance(importance, int) \
            or not cfg.IMPORTANCE_MIN <= importance <= cfg.IMPORTANCE_MAX:
        raise ValueError(f"Importance must be an integer between {cfg.IMPORTANCE_MIN} and {cfg.IMPORTANCE_MAX}.")
    if effort is None or isinstance(effort, bool) or math.isnan(effort) or effort < 0:
        raise ValueError("Estimated effort cannot be negative.")
    if capacity is None or math.isnan(capacity) or capacity <= 0:
        raise ValueError("Average daily capacity must be greater than zero.")


def urgency(slack_days: float, overdue: bool = False) -> float:
    if overdue:
        return 1.0
    exponent = max(min(cfg.SAPI_SIGMOID_STEEPNESS * slack_days, 50.0), -50.0)
    return 1.0 / (1.0 + math.exp(exponent))


def calculate_sapi(due_date: date, today: date, importance: int, remaining_effort: float,
                   avg_daily_capacity: float, blocked_count: int = 0, status: str = "Todo") -> float:
    """Return the priority score in [0, 100] (0 for Done tasks)."""
    _validate(importance, remaining_effort, avg_daily_capacity)
    if status == "Done":
        return 0.0
    capacity = max(avg_daily_capacity, cfg.SAPI_MIN_CAPACITY)
    days_left = (due_date - today).days
    slack = days_left - remaining_effort / capacity
    u = urgency(slack, overdue=days_left < 0)
    w = cfg.SAPI_IMPORTANCE_BASE + cfg.SAPI_IMPORTANCE_STEP * importance
    f = 1.0 + cfg.SAPI_EFFORT_GAIN * math.log(1.0 + remaining_effort)
    b = 1.0 + cfg.SAPI_DEPENDENCY_STEP * min(max(blocked_count, 0), cfg.SAPI_DEPENDENCY_CAP)
    return round(min(max(100.0 * u * w * f * b, 0.0), 100.0), 1)


def priority_label(score: float) -> str:
    for threshold, label in cfg.SAPI_LABELS:
        if score >= threshold:
            return label
    return "Low"


def blocked_counts(edges: list[tuple[int, int]], active_ids: set[int]) -> dict[int, int]:
    """How many active tasks depend (directly) on each task."""
    counts: dict[int, int] = {}
    for task_id, prereq_id in edges:
        if task_id in active_ids and prereq_id in active_ids:
            counts[prereq_id] = counts.get(prereq_id, 0) + 1
    return counts


def rank_tasks(tasks: list[TaskItem], edges: list[tuple[int, int]], today: date,
               avg_daily_capacity: float) -> list[dict]:
    """Return tasks with score + label, highest priority first (Done tasks last)."""
    active = {t.id for t in tasks if t.status != "Done"}
    blocked = blocked_counts(edges, active)
    ranked = []
    for t in tasks:
        score = calculate_sapi(t.due, today, t.importance, t.remaining, avg_daily_capacity,
                               blocked.get(t.id, 0), t.status)
        ranked.append({"task": t, "score": score, "label": priority_label(score) if t.status != "Done" else "Done"})
    ranked.sort(key=lambda r: (r["task"].status == "Done", -r["score"], r["task"].due, r["task"].id))
    return ranked
