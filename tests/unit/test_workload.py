"""Unit tests - FR-03 workload analysis."""
from datetime import date, timedelta

import pytest

from app.models.domain import TaskItem
from app.services.workload_service import AvailabilityProfile, workload_for_period

TODAY = date(2026, 3, 2)   # Monday


def task(i, due_in, effort, done=0.0, status="Todo"):
    return TaskItem(i, f"t{i}", 1, "C", TODAY + timedelta(days=due_in), 3, effort, done, status)


def profile(h=2.0):
    return AvailabilityProfile({d: h for d in range(7)})


def test_ut_wrk_01_total_is_correct_for_a_week():
    res = workload_for_period([task(1, 2, 6.0)], profile(), TODAY, TODAY, TODAY + timedelta(days=6))
    assert res["total_workload_hours"] == pytest.approx(6.0)          # 6h spread over 3 days = 2h/day
    assert res["capacity_hours"] == pytest.approx(14.0)
    assert res["due_in_period_hours"] == pytest.approx(6.0)


def test_ut_wrk_02_capacity_not_exceeded():
    res = workload_for_period([task(1, 3, 4.0)], profile(2.0), TODAY, TODAY, TODAY + timedelta(days=3))
    assert not res["overloaded"] and res["overloaded_days"] == []


def test_ut_wrk_03_capacity_exceeded_flags_days():
    res = workload_for_period([task(1, 1, 8.0)], profile(2.0), TODAY, TODAY, TODAY + timedelta(days=2))
    assert res["overloaded"]
    assert res["overloaded_days"] == [TODAY.isoformat(), (TODAY + timedelta(days=1)).isoformat()]


def test_ut_wrk_04_empty_task_list():
    res = workload_for_period([], profile(), TODAY, TODAY, TODAY + timedelta(days=6))
    assert res["total_workload_hours"] == 0 and not res["overloaded"]


def test_ut_wrk_05_zero_available_hours():
    res = workload_for_period([task(1, 1, 2.0)], profile(0.0), TODAY, TODAY, TODAY + timedelta(days=1))
    assert res["overloaded"] and res["utilization_pct"] is None
    empty = workload_for_period([], profile(0.0), TODAY, TODAY, TODAY)
    assert not empty["overloaded"]


def test_ut_wrk_06_done_tasks_and_partial_progress():
    res = workload_for_period([task(1, 1, 4.0, status="Done"), task(2, 1, 4.0, done=3.0)],
                              profile(), TODAY, TODAY, TODAY + timedelta(days=1))
    assert res["total_workload_hours"] == pytest.approx(1.0)


def test_ut_wrk_07_date_override_changes_capacity():
    p = AvailabilityProfile({d: 2.0 for d in range(7)}, {TODAY.isoformat(): 0.5})
    assert p.capacity_on(TODAY) == 0.5 and p.capacity_on(TODAY + timedelta(days=1)) == 2.0


def test_ut_wrk_08_end_before_start_rejected():
    with pytest.raises(ValueError):
        workload_for_period([], profile(), TODAY, TODAY, TODAY - timedelta(days=1))


def test_ut_wrk_09_overdue_task_loads_today():
    res = workload_for_period([task(1, -2, 3.0)], profile(), TODAY, TODAY, TODAY)
    assert res["total_workload_hours"] == pytest.approx(3.0) and res["overloaded"]
