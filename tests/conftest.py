"""Isolated test configuration: temp database per test + test-only JWT secret.
The demo database (planner.db) is never opened by the tests."""
import os
import tempfile
from datetime import date, timedelta

# Must be set before app modules read settings. CI supplies JWT_SECRET; locally we use a test-only value.
os.environ.setdefault("JWT_SECRET", "test-only-secret-not-real-0123456789abcdef0123456789")
os.environ["PLANNER_DB"] = os.path.join(tempfile.mkdtemp(prefix="planner_test_"), "import_guard.db")

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.db.database import connect, init_db


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    monkeypatch.setenv("PLANNER_DB", path)
    init_db()
    return path


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


@pytest.fixture
def client(db_path):
    with TestClient(app) as c:
        yield c


PASSWORD = "Passw0rdTest"


def register_and_login(client, username, password=PASSWORD):
    r = client.post("/auth/register", json={"username": username, "email": f"{username}@test.local",
                                            "password": password, "full_name": username.title()})
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def user_a(client):
    return register_and_login(client, "alice")


@pytest.fixture
def user_b(client):
    return register_and_login(client, "bob")


def iso(offset_days: int) -> str:
    return (date.today() + timedelta(days=offset_days)).isoformat()


def make_course(client, headers, name="Software Engineering", code="SE101"):
    r = client.post("/courses", json={"name": name, "code": code}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def make_task(client, headers, course_id, title="Task", due=5, importance=3, effort=2.0, status="Todo"):
    r = client.post("/tasks", json={"course_id": course_id, "title": title, "due_date": iso(due),
                                    "importance": importance, "effort_hours": effort, "status": status},
                    headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def set_all_weekdays(client, headers, hours):
    for wd in range(7):
        r = client.put(f"/availability/weekday/{wd}", json={"hours": hours}, headers=headers)
        assert r.status_code == 200, r.text
