"""Demo data: 2 students (6-7 courses each, 8-12 tasks per course) + 1 admin.

Run:  python -m app.db.seed            (adds demo data if the DB has no users)
      python -m app.db.seed --reset    (wipes the demo database first)
Demo-only passwords (never use these for real accounts):
      student1 / Student1234    student2 / Student5678    admin / Admin12345
"""
from __future__ import annotations

import os
import random
import sys
from datetime import date, timedelta

from app.core.security import hash_password
from app.db.database import connect, init_db
from app.repositories import availability_repo, course_repo, task_repo, user_repo
from app.core.config import get_settings

DEMO_USERS = [
    {"username": "student1", "email": "student1@demo.local", "full_name": "Ali Raza", "password": "Student1234",
     "week": [3, 3, 3, 3, 2.5, 4, 2], "seed": 11, "overrides": {3: 1.0, 9: 0.5},
     "courses": [("Software Engineering", "CSC3109"), ("Database Systems", "CSC2204"),
                 ("Data Structures", "CSC2101"), ("Operating Systems", "CSC3205"),
                 ("Computer Networks", "CSC3301"), ("Technical Writing", "HUM2102"),
                 ("Statistics", "MTH2201")]},
    {"username": "student2", "email": "student2@demo.local", "full_name": "Sara Ahmed", "password": "Student5678",
     "week": [2.5, 2.5, 3, 2.5, 2, 3.5, 1.5], "seed": 29, "overrides": {5: 0.0},
     "courses": [("Programming Fundamentals", "CSC1101"), ("Discrete Mathematics", "MTH1203"),
                 ("Linear Algebra", "MTH2105"), ("Web Engineering", "CSC3220"),
                 ("Human Computer Interaction", "CSC3310"), ("Business Communication", "HUM1105")]},
]
ADMIN = {"username": "admin", "email": "admin@demo.local", "full_name": "System Admin", "password": "Admin12345"}

# kind -> (importance choices, effort range in hours)
KINDS = {
    "Quiz": ([2, 3], (1.0, 2.5)), "Assignment": ([3, 4], (2.0, 6.0)), "Lab": ([2, 3], (1.5, 3.5)),
    "Presentation": ([4], (3.0, 6.0)), "Midterm Exam": ([5], (8.0, 14.0)), "Final Exam": ([5], (10.0, 18.0)),
}
CHAIN = [("Project Proposal", 3, (1.5, 3.0)), ("Project Prototype", 4, (6.0, 12.0)), ("Project Final Report", 5, (4.0, 8.0))]


def _course_tasks(rng: random.Random, today: date) -> list[dict]:
    tasks = []
    start = rng.randint(-12, 4)
    for i, (title, imp, eff) in enumerate(CHAIN):
        tasks.append({"title": title, "imp": imp, "eff": round(rng.uniform(*eff) * 2) / 2,
                      "due": today + timedelta(days=start + i * rng.randint(9, 15)), "chain": i})
    extra = rng.randint(5, 9)                      # + 3 chained = 8..12 tasks
    counters: dict[str, int] = {}
    for _ in range(extra):
        kind = rng.choice(["Quiz", "Quiz", "Assignment", "Assignment", "Lab", "Presentation", "Midterm Exam", "Final Exam"])
        counters[kind] = counters.get(kind, 0) + 1
        imps, eff = KINDS[kind]
        title = kind if kind in ("Midterm Exam", "Final Exam", "Presentation") and counters[kind] == 1 else f"{kind} {counters[kind]}"
        offset = rng.randint(-10, 50) if "Final" not in kind else rng.randint(35, 55)
        tasks.append({"title": title, "imp": rng.choice(imps), "eff": round(rng.uniform(*eff) * 2) / 2,
                      "due": today + timedelta(days=offset), "chain": None})
    seen, unique = set(), []
    for t in tasks:                                # guarantee unique titles within a course
        base, n = t["title"], 2
        while t["title"] in seen:
            t["title"] = f"{base} ({n})"; n += 1
        seen.add(t["title"]); unique.append(t)
    return unique


def seed_demo(conn, today: date | None = None) -> dict:
    today = today or date.today()
    summary = {}
    for spec in DEMO_USERS:
        rng = random.Random(spec["seed"])
        uid = user_repo.create(conn, spec["username"], spec["email"], spec["full_name"],
                               hash_password(spec["password"]), "student")
        for wd, hours in enumerate(spec["week"]):
            availability_repo.set_weekday(conn, uid, wd, hours)
        for offset, hours in spec["overrides"].items():
            availability_repo.set_date(conn, uid, (today + timedelta(days=offset)).isoformat(), hours)
        n_tasks = 0
        for name, code in spec["courses"]:
            cid = course_repo.create(conn, uid, name, code)
            chain_ids: dict[int, int] = {}
            chain_done: dict[int, bool] = {}
            tasks = _course_tasks(rng, today)
            tasks.sort(key=lambda t: (t["due"], t["chain"] if t["chain"] is not None else 9))
            for t in tasks:
                days = (t["due"] - today).days
                status, done_h = "Todo", 0.0
                if days < -2 and rng.random() < 0.85:
                    status = "Done"
                elif 0 <= days <= 10 and rng.random() < 0.25:
                    status, done_h = "In Progress", round(t["eff"] * rng.choice([0.25, 0.5]) * 2) / 2
                if t["chain"] is not None and t["chain"] > 0 and not chain_done.get(t["chain"] - 1, False):
                    status = "Todo" if status == "Done" else status   # integrity: prerequisite not finished
                    done_h = 0.0 if status == "Todo" else done_h
                if status == "Done":
                    done_h = t["eff"]
                tid = task_repo.create(conn, uid, cid, t["title"], t["due"].isoformat(), t["imp"], t["eff"], status, done_h)
                n_tasks += 1
                if t["chain"] is not None:
                    chain_ids[t["chain"]] = tid
                    chain_done[t["chain"]] = status == "Done"
                    if t["chain"] > 0:
                        task_repo.add_edge(conn, tid, chain_ids[t["chain"] - 1])
        summary[spec["username"]] = {"courses": len(spec["courses"]), "tasks": n_tasks}
    user_repo.create(conn, ADMIN["username"], ADMIN["email"], ADMIN["full_name"], hash_password(ADMIN["password"]), "admin")
    return summary


def main(argv: list[str]) -> None:
    path = get_settings().db_path
    if "--reset" in argv and os.path.exists(path):
        os.remove(path)
    init_db()
    conn = connect()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            print(f"Database {path} already contains users - nothing seeded (use --reset to rebuild).")
            return
        print("Seeded demo data:", seed_demo(conn))
        print("Demo logins: student1 / Student1234 | student2 / Student5678 | admin / Admin12345")
    finally:
        conn.close()


if __name__ == "__main__":
    main(sys.argv[1:])
