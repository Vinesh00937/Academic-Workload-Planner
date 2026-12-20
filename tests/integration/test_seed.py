"""Integration test - demo seed data meets the project brief and is created in an isolated DB."""
from app.db.seed import seed_demo


def test_it_seed_01_demo_dataset_matches_brief(conn):
    summary = seed_demo(conn)
    assert set(summary) == {"student1", "student2"}
    for username in summary:
        uid = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()[0]
        courses = conn.execute("SELECT id FROM courses WHERE user_id = ?", (uid,)).fetchall()
        assert 6 <= len(courses) <= 7
        for c in courses:
            n = conn.execute("SELECT COUNT(*) FROM tasks WHERE course_id = ?", (c["id"],)).fetchone()[0]
            assert 8 <= n <= 12
    bad = conn.execute("SELECT COUNT(*) FROM task_dependencies d JOIN tasks a ON a.id = d.task_id "
                       "JOIN tasks p ON p.id = d.prerequisite_id WHERE a.status = 'Done' AND p.status != 'Done'").fetchone()[0]
    assert bad == 0
    assert conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0] == 1
    hashes = [r[0] for r in conn.execute("SELECT password_hash FROM users")]
    assert all(h.startswith("$2") for h in hashes)


def test_it_seed_02_seeded_user_can_log_in_and_schedule(client, conn):
    seed_demo(conn)
    r = client.post("/auth/login", json={"username": "student1", "password": "Student1234"})
    assert r.status_code == 200
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert len(client.get("/tasks", headers=h).json()) > 40
    sched = client.post("/schedule", headers=h).json()
    assert sched["allocations"] and "unschedulable" in sched
