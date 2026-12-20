"""Unit tests - FR-05 schedule generation."""
from collections import defaultdict
from datetime import date, timedelta

import pytest

from app.models.domain import TaskItem
from app.services.scheduler_service import generate_schedule
from app.services.workload_service import AvailabilityProfile

TODAY = date(2026, 3, 2)


def task(i, due_in, effort, imp=3, course=1, done=0.0, status="Todo"):
    return TaskItem(i, f"t{i}", course, f"C{course}", TODAY + timedelta(days=due_in), imp, effort, done, status)


def prof(h=3.0):
    return AvailabilityProfile({d: h for d in range(7)})


def per_day(res):
    d = defaultdict(float)
    for a in res["allocations"]:
        d[a["date"]] += a["hours"]
    return d


def per_task(res):
    d = defaultdict(float)
    for a in res["allocations"]:
        d[a["task_id"]] += a["hours"]
    return d


def test_ut_sch_01_capacity_never_exceeded():
    tasks = [task(i, 6, 7.0) for i in range(1, 5)]
    res = generate_schedule(tasks, [], prof(3.0), TODAY)
    assert all(h <= 3.0 + 1e-9 for h in per_day(res).values())


def test_ut_sch_02_allocation_never_exceeds_remaining_effort():
    tasks = [task(1, 5, 4.0, done=1.0), task(2, 5, 2.5)]
    res = generate_schedule(tasks, [], prof(), TODAY)
    got = per_task(res)
    assert got[1] == pytest.approx(3.0) and got[2] == pytest.approx(2.5)
    assert res["unschedulable"] == []


def test_ut_sch_03_deadlines_respected():
    tasks = [task(1, 2, 5.0), task(2, 10, 5.0)]
    res = generate_schedule(tasks, [], prof(), TODAY)
    due = {t.id: t.due.isoformat() for t in tasks}
    assert all(a["date"] <= due[a["task_id"]] for a in res["allocations"])


def test_ut_sch_04_prerequisite_finished_before_dependent_starts():
    tasks = [task(1, 8, 4.0, imp=1), task(2, 8, 4.0, imp=5)]    # task 2 is more important but depends on 1
    res = generate_schedule(tasks, [(2, 1)], prof(), TODAY)
    order = [a["task_id"] for a in res["allocations"]]
    first_dependent = order.index(2)
    assert sum(a["hours"] for a in res["allocations"][:first_dependent] if a["task_id"] == 1) == pytest.approx(4.0)


def test_ut_sch_05_unschedulable_task_is_reported_not_dropped():
    tasks = [task(1, 1, 20.0)]                                   # 2 days * 3h = 6h available
    res = generate_schedule(tasks, [], prof(3.0), TODAY)
    assert [u["task_id"] for u in res["unschedulable"]] == [1]
    assert res["unschedulable"][0]["unscheduled_hours"] == pytest.approx(14.0)
    assert "Short by" in res["unschedulable"][0]["reason"]
    assert per_task(res)[1] == pytest.approx(6.0)               # partial work is still planned


def test_ut_sch_06_overdue_task_reported():
    res = generate_schedule([task(1, -2, 2.0)], [], prof(), TODAY)
    assert "overdue" in res["unschedulable"][0]["reason"].lower() and res["allocations"] == []


def test_ut_sch_07_dependent_of_unschedulable_prerequisite_is_reported():
    tasks = [task(1, 0, 30.0), task(2, 5, 2.0)]
    res = generate_schedule(tasks, [(2, 1)], prof(), TODAY)
    ids = {u["task_id"] for u in res["unschedulable"]}
    assert ids == {1, 2}
    assert "prerequisite" in [u for u in res["unschedulable"] if u["task_id"] == 2][0]["reason"].lower()


def test_ut_sch_08_zero_capacity_everything_unschedulable():
    res = generate_schedule([task(1, 3, 2.0)], [], prof(0.0), TODAY)
    assert res["allocations"] == [] and len(res["unschedulable"]) == 1


def test_ut_sch_09_session_length_respected():
    res = generate_schedule([task(1, 6, 5.0)], [], prof(5.0), TODAY, session_hours=1.5)
    assert all(a["hours"] <= 1.5 + 1e-9 for a in res["allocations"])
    assert sum(a["hours"] for a in res["allocations"]) == pytest.approx(5.0)


def test_ut_sch_10_max_course_hours_per_day_respected():
    tasks = [task(1, 6, 6.0, course=1), task(2, 6, 6.0, course=2)]
    res = generate_schedule(tasks, [], prof(4.0), TODAY, session_hours=1.0, max_course_hours_per_day=2.0)
    by_day_course = defaultdict(float)
    for a in res["allocations"]:
        by_day_course[(a["date"], a["course"])] += a["hours"]
    assert max(by_day_course.values()) <= 2.0 + 1e-9


def test_ut_sch_11_done_tasks_are_ignored_and_empty_input_is_safe():
    res = generate_schedule([task(1, 3, 2.0, status="Done")], [], prof(), TODAY)
    assert res["allocations"] == [] and res["unschedulable"] == []
    assert generate_schedule([], [], prof(), TODAY)["daily"] == []


def test_ut_sch_12_higher_priority_task_is_scheduled_first():
    tasks = [task(1, 20, 2.0, imp=1), task(2, 3, 2.0, imp=5)]
    res = generate_schedule(tasks, [], prof(2.0), TODAY)
    assert res["allocations"][0]["task_id"] == 2


def test_ut_sch_13_invalid_parameters_rejected():
    with pytest.raises(ValueError):
        generate_schedule([], [], prof(), TODAY, session_hours=0)
    with pytest.raises(ValueError):
        generate_schedule([], [], prof(), TODAY, max_course_hours_per_day=-1)


def test_ut_sch_14_deterministic():
    tasks = [task(i, 5 + i, 3.0) for i in range(1, 6)]
    assert generate_schedule(tasks, [], prof(), TODAY) == generate_schedule(tasks, [], prof(), TODAY)
