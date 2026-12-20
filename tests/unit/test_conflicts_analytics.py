"""Unit tests - FR-04 conflict detection and FR-07 analytics."""
from datetime import date, timedelta

import pytest

from app.models.domain import TaskItem
from app.services.analytics_service import compute_progress
from app.services.conflict_service import detect_conflicts
from app.services.workload_service import AvailabilityProfile

TODAY = date(2026, 3, 2)


def task(i, due_in, effort, done=0.0, status="Todo", course=1):
    return TaskItem(i, f"t{i}", course, f"C{course}", TODAY + timedelta(days=due_in), 3, effort, done, status)


def prof(h=2.0):
    return AvailabilityProfile({d: h for d in range(7)})


def kinds(conflicts):
    return {c["type"] for c in conflicts}


def test_ut_cfl_01_no_conflicts_for_light_load():
    assert detect_conflicts([task(1, 10, 2.0)], [], prof(), TODAY) == []


def test_ut_cfl_02_overloaded_day_and_insufficient_time():
    found = detect_conflicts([task(1, 1, 10.0)], [], prof(2.0), TODAY)
    assert {"OVERLOADED_DAY", "INSUFFICIENT_TIME", "OVERLOADED_PERIOD"} <= kinds(found)


def test_ut_cfl_03_clustered_deadlines():
    tasks = [task(1, 5, 1.0), task(2, 6, 1.0), task(3, 7, 1.0)]
    assert "CLUSTERED_DEADLINES" in kinds(detect_conflicts(tasks, [], prof(), TODAY))
    spread = [task(1, 5, 1.0), task(2, 9, 1.0), task(3, 14, 1.0)]
    assert "CLUSTERED_DEADLINES" not in kinds(detect_conflicts(spread, [], prof(), TODAY))


def test_ut_cfl_04_dependency_finishes_after_dependent_deadline():
    tasks = [task(1, 9, 1.0), task(2, 4, 1.0)]                  # 2 depends on 1 but 1 is due later
    found = detect_conflicts(tasks, [(2, 1)], prof(), TODAY)
    assert "DEPENDENCY_DEADLINE" in kinds(found)


def test_ut_cfl_05_dependency_without_enough_combined_time():
    tasks = [task(1, 2, 4.0), task(2, 2, 4.0)]                  # 8h needed, 3 days * 2h = 6h
    assert "DEPENDENCY_DEADLINE" in kinds(detect_conflicts(tasks, [(2, 1)], prof(2.0), TODAY))


def test_ut_cfl_06_overdue_detected_and_done_ignored():
    found = detect_conflicts([task(1, -1, 2.0), task(2, -1, 2.0, status="Done")], [], prof(), TODAY)
    assert [c["task_ids"] for c in found if c["type"] == "OVERDUE"] == [[1]]


def test_ut_ana_01_progress_values_are_derived_from_data():
    tasks = [task(1, -1, 2.0, status="Done"), task(2, -3, 4.0), task(3, 5, 6.0, done=2.0, status="In Progress"),
             task(4, 6, 1.0, course=2)]
    res = compute_progress(tasks, TODAY)
    assert res["completed_tasks"] == 1 and res["pending_tasks"] == 3 and res["overdue_tasks"] == 1
    assert res["remaining_workload_hours"] == pytest.approx(4.0 + 4.0 + 1.0)
    assert res["completion_pct"] == 25.0 and res["in_progress_tasks"] == 1
    assert {c["course"] for c in res["by_course"]} == {"C1", "C2"}


def test_ut_ana_02_empty_task_list():
    res = compute_progress([], TODAY)
    assert res["completion_pct"] == 0.0 and res["total_tasks"] == 0 and res["remaining_workload_hours"] == 0


def test_ut_ana_03_values_change_when_data_changes():
    base = [task(1, 3, 2.0), task(2, 3, 2.0)]
    before = compute_progress(base, TODAY)["completion_pct"]
    base[0].status = "Done"
    assert compute_progress(base, TODAY)["completion_pct"] > before
