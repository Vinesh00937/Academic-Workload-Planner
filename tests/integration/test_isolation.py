"""Integration tests - NFR-08 privacy: user B must never reach user A's records."""
from tests.conftest import iso, make_course, make_task


def test_it_iso_01_user_b_cannot_read_update_or_delete_user_a_task(client, user_a, user_b):
    course = make_course(client, user_a)
    task = make_task(client, user_a, course["id"], title="Secret task")
    tid = task["id"]
    assert client.get(f"/tasks/{tid}", headers=user_a).status_code == 200
    assert any(t["id"] == tid for t in client.get("/tasks", headers=user_a).json())
    # User B
    assert client.get(f"/tasks/{tid}", headers=user_b).status_code == 404
    assert client.get("/tasks", headers=user_b).json() == []
    assert client.put(f"/tasks/{tid}", json={"title": "hacked"}, headers=user_b).status_code == 404
    assert client.delete(f"/tasks/{tid}", headers=user_b).status_code == 404
    # untouched for A
    assert client.get(f"/tasks/{tid}", headers=user_a).json()["title"] == "Secret task"


def test_it_iso_02_user_b_cannot_touch_user_a_course(client, user_a, user_b):
    course = make_course(client, user_a)
    cid = course["id"]
    assert client.get("/courses", headers=user_b).json() == []
    assert client.put(f"/courses/{cid}", json={"name": "x", "code": "X1"}, headers=user_b).status_code == 404
    assert client.delete(f"/courses/{cid}", headers=user_b).status_code == 404
    r = client.post("/tasks", json={"course_id": cid, "title": "t", "due_date": iso(3), "importance": 3,
                                    "effort_hours": 1}, headers=user_b)
    assert r.status_code == 404
    assert len(client.get("/courses", headers=user_a).json()) == 1


def test_it_iso_03_dependencies_cannot_cross_users(client, user_a, user_b):
    ca, cb = make_course(client, user_a), make_course(client, user_b, code="B1")
    ta = make_task(client, user_a, ca["id"], title="A task")
    tb = make_task(client, user_b, cb["id"], title="B task")
    assert client.post(f"/tasks/{tb['id']}/dependencies", json={"prerequisite_id": ta["id"]}, headers=user_b).status_code == 404
    assert client.post(f"/tasks/{ta['id']}/dependencies", json={"prerequisite_id": tb["id"]}, headers=user_b).status_code == 404
    assert client.get("/dependencies", headers=user_a).json() == []


def test_it_iso_04_analytics_conflicts_schedule_and_workload_are_per_user(client, user_a, user_b):
    ca = make_course(client, user_a)
    for i in range(3):
        make_task(client, user_a, ca["id"], title=f"T{i}", due=2, effort=5.0)
    a = client.get("/analytics", headers=user_a).json()
    b = client.get("/analytics", headers=user_b).json()
    assert a["total_tasks"] == 3 and b["total_tasks"] == 0 and b["remaining_workload_hours"] == 0
    assert client.get("/conflicts", headers=user_b).json() == []
    sched = client.post("/schedule", headers=user_b).json()
    assert sched["allocations"] == [] and sched["unschedulable"] == []
    assert client.get("/workload", headers=user_b).json()["total_workload_hours"] == 0


def test_it_iso_05_availability_is_per_user_and_errors_do_not_leak(client, user_a, user_b):
    client.put("/availability/weekday/0", json={"hours": 5}, headers=user_a)
    wk_b = client.get("/availability", headers=user_b).json()["weekday"]
    assert all(d["hours"] == 0 for d in wk_b)
    ca = make_course(client, user_a)
    tid = make_task(client, user_a, ca["id"], title="Private title")["id"]
    err = client.get(f"/tasks/{tid}", headers=user_b)
    assert "Private title" not in err.text and "alice" not in err.text
