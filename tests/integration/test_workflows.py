"""Integration tests - end-to-end business workflows through the API + SQLite."""
from collections import defaultdict
from datetime import date, timedelta

import pytest

from tests.conftest import iso, make_course, make_task, set_all_weekdays


def test_it_tsk_01_create_task_priority_persist_and_retrieve(client, user_a):
    course = make_course(client, user_a)
    set_all_weekdays(client, user_a, 3.0)
    created = make_task(client, user_a, course["id"], title="Final report", due=4, importance=4, effort=6.0)
    assert 0 <= created["priority_score"] <= 100 and created["priority_label"] in {"Low", "Medium", "High", "Critical"}
    got = client.get(f"/tasks/{created['id']}", headers=user_a).json()
    assert (got["title"], got["due_date"], got["importance"], got["effort_hours"], got["status"]) == \
           ("Final report", iso(4), 4, 6.0, "Todo")
    assert got["priority_score"] == created["priority_score"]
    listed = client.get("/tasks", headers=user_a).json()
    assert [t["id"] for t in listed] == [created["id"]]


def test_it_tsk_02_crud_and_validation(client, user_a):
    course = make_course(client, user_a)
    tid = make_task(client, user_a, course["id"])["id"]
    upd = client.put(f"/tasks/{tid}", json={"title": "Renamed", "importance": 5, "effort_hours": 3.5}, headers=user_a)
    assert upd.status_code == 200 and upd.json()["title"] == "Renamed" and upd.json()["importance"] == 5
    bad = [{"importance": 9}, {"importance": 0}, {"effort_hours": -2}, {"effort_hours": 0}, {"due_date": "31-12-2026"},
           {"status": "Finished"}, {"title": "  "}, {"hours_done": 99}]
    for body in bad:
        assert client.put(f"/tasks/{tid}", json=body, headers=user_a).status_code == 422, body
    assert client.delete(f"/tasks/{tid}", headers=user_a).status_code == 204
    assert client.get(f"/tasks/{tid}", headers=user_a).status_code == 404


def test_it_tsk_03_course_crud_and_duplicate_code(client, user_a):
    c = make_course(client, user_a, code="se101")
    assert c["code"] == "SE101"
    assert client.post("/courses", json={"name": "Other", "code": "SE101"}, headers=user_a).status_code == 409
    assert client.put(f"/courses/{c['id']}", json={"name": "SE Renamed", "code": "SE102"}, headers=user_a).json()["name"] == "SE Renamed"
    assert client.post("/courses", json={"name": "", "code": "X"}, headers=user_a).status_code == 422
    make_task(client, user_a, c["id"])
    assert client.delete(f"/courses/{c['id']}", headers=user_a).status_code == 204
    assert client.get("/tasks", headers=user_a).json() == []          # tasks removed with course


def test_it_dep_01_completion_rules_through_the_api(client, user_a):
    course = make_course(client, user_a)
    pre = make_task(client, user_a, course["id"], title="Prototype", due=3)
    dep = make_task(client, user_a, course["id"], title="Report", due=6)
    r = client.post(f"/tasks/{dep['id']}/dependencies", json={"prerequisite_id": pre["id"]}, headers=user_a)
    assert r.status_code == 201
    blocked = client.put(f"/tasks/{dep['id']}", json={"status": "Done"}, headers=user_a)
    assert blocked.status_code == 409 and "Prototype" in blocked.json()["detail"]
    assert client.put(f"/tasks/{pre['id']}", json={"status": "Done"}, headers=user_a).status_code == 200
    assert client.put(f"/tasks/{dep['id']}", json={"status": "Done"}, headers=user_a).status_code == 200
    reopen = client.put(f"/tasks/{pre['id']}", json={"status": "Todo"}, headers=user_a)
    assert reopen.status_code == 409


def test_it_dep_02_self_and_circular_dependencies_rejected(client, user_a):
    course = make_course(client, user_a)
    a, b, c = (make_task(client, user_a, course["id"], title=n)["id"] for n in "abc")
    post = lambda t, p: client.post(f"/tasks/{t}/dependencies", json={"prerequisite_id": p}, headers=user_a)
    assert post(a, a).status_code == 422
    assert post(b, a).status_code == 201 and post(c, b).status_code == 201
    assert post(a, c).status_code == 422                       # a -> c -> b -> a would be a cycle
    assert post(b, a).status_code == 422                       # duplicate
    assert client.delete(f"/tasks/{c}/dependencies/{b}", headers=user_a).status_code == 204
    assert post(a, c).status_code == 201                       # now allowed


def test_it_sch_01_schedule_respects_capacity_and_constraints(client, user_a):
    course = make_course(client, user_a)
    set_all_weekdays(client, user_a, 3.0)
    t1 = make_task(client, user_a, course["id"], title="Proposal", due=6, effort=4.0, importance=2)
    t2 = make_task(client, user_a, course["id"], title="Report", due=8, effort=5.0, importance=5)
    make_task(client, user_a, course["id"], title="Quiz", due=3, effort=2.0, importance=3)
    client.post(f"/tasks/{t2['id']}/dependencies", json={"prerequisite_id": t1["id"]}, headers=user_a)
    res = client.post("/schedule", headers=user_a).json()
    per_day, per_task = defaultdict(float), defaultdict(float)
    for a in res["allocations"]:
        per_day[a["date"]] += a["hours"]
        per_task[a["task_id"]] += a["hours"]
    assert max(per_day.values()) <= 3.0 + 1e-9
    assert per_task[t1["id"]] == pytest.approx(4.0) and per_task[t2["id"]] == pytest.approx(5.0)
    due = {t1["id"]: iso(6), t2["id"]: iso(8)}
    assert all(a["date"] <= due[a["task_id"]] for a in res["allocations"] if a["task_id"] in due)
    order = [a for a in res["allocations"]]
    first_dep = next(i for i, a in enumerate(order) if a["task_id"] == t2["id"])
    assert sum(a["hours"] for a in order[:first_dep] if a["task_id"] == t1["id"]) == pytest.approx(4.0)
    assert res["unschedulable"] == []


def test_it_sch_02_unschedulable_work_is_reported(client, user_a):
    course = make_course(client, user_a)
    set_all_weekdays(client, user_a, 1.0)
    tid = make_task(client, user_a, course["id"], title="Huge", due=2, effort=40.0)["id"]
    res = client.post("/schedule", headers=user_a).json()
    assert [u["task_id"] for u in res["unschedulable"]] == [tid]
    assert sum(a["hours"] for a in res["allocations"]) <= 3.0 + 1e-9


def test_it_sch_03_preferences_and_date_override_affect_schedule(client, user_a):
    course = make_course(client, user_a)
    set_all_weekdays(client, user_a, 4.0)
    make_task(client, user_a, course["id"], title="Work", due=3, effort=6.0)
    assert client.put("/preferences", json={"session_hours": 1.0}, headers=user_a).status_code == 200
    client.put(f"/availability/date/{iso(0)}", json={"hours": 0.0}, headers=user_a)
    res = client.post("/schedule", headers=user_a).json()
    assert all(a["hours"] <= 1.0 for a in res["allocations"])
    assert all(a["date"] != iso(0) for a in res["allocations"])
    assert client.put("/preferences", json={"session_hours": 0}, headers=user_a).status_code == 422
    assert client.put("/availability/weekday/9", json={"hours": 2}, headers=user_a).status_code == 422
    assert client.put("/availability/weekday/1", json={"hours": 30}, headers=user_a).status_code == 422
    assert client.delete(f"/availability/date/{iso(0)}", headers=user_a).status_code == 204
    assert client.delete(f"/availability/date/{iso(0)}", headers=user_a).status_code == 404


def test_it_ana_01_workload_conflicts_and_analytics_reflect_data(client, user_a):
    course = make_course(client, user_a)
    set_all_weekdays(client, user_a, 2.0)
    t = make_task(client, user_a, course["id"], title="Crunch", due=1, effort=12.0)
    make_task(client, user_a, course["id"], title="Old", due=-3, effort=1.0)
    done = make_task(client, user_a, course["id"], title="Done one", due=-5, effort=1.0, status="Done")
    wl = client.get("/workload", headers=user_a).json()
    assert wl["overloaded"] and wl["total_workload_hours"] > 0
    types = {c["type"] for c in client.get("/conflicts", headers=user_a).json()}
    assert {"OVERDUE", "OVERLOADED_DAY", "INSUFFICIENT_TIME"} <= types
    before = client.get("/analytics", headers=user_a).json()
    assert before["completed_tasks"] == 1 and before["overdue_tasks"] == 1 and before["pending_tasks"] == 2
    client.put(f"/tasks/{t['id']}", json={"status": "Done"}, headers=user_a)
    after = client.get("/analytics", headers=user_a).json()
    assert after["completed_tasks"] == 2 and after["completion_pct"] > before["completion_pct"]
    assert after["remaining_workload_hours"] < before["remaining_workload_hours"]
    assert client.get("/workload?start=2026-05-10&end=2026-05-01", headers=user_a).status_code == 422


def test_it_sec_01_test_database_is_isolated_from_demo_database(db_path):
    from app.core.config import ROOT, get_settings
    assert get_settings().db_path == db_path
    assert str(ROOT / "planner.db") != db_path
