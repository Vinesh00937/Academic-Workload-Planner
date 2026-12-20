"""Task + dependency persistence. EVERY query is scoped by user_id (NFR-08)."""
from __future__ import annotations

_BASE = (
    "SELECT t.*, c.name AS course_name, c.code AS course_code "
    "FROM tasks t JOIN courses c ON c.id = t.course_id "
)


def create(conn, user_id: int, course_id: int, title: str, due_date: str, importance: int,
           effort_hours: float, status: str = "Todo", hours_done: float = 0.0) -> int:
    cur = conn.execute(
        "INSERT INTO tasks (user_id, course_id, title, due_date, importance, effort_hours, hours_done, status) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (user_id, course_id, title, due_date, importance, effort_hours, hours_done, status),
    )
    conn.commit()
    return cur.lastrowid


def list_for_user(conn, user_id: int, course_id: int | None = None):
    sql = _BASE + "WHERE t.user_id = ? "
    args: list = [user_id]
    if course_id is not None:
        sql += "AND t.course_id = ? "
        args.append(course_id)
    return conn.execute(sql + "ORDER BY t.due_date, t.id", args).fetchall()


def get(conn, user_id: int, task_id: int):
    return conn.execute(_BASE + "WHERE t.id = ? AND t.user_id = ?", (task_id, user_id)).fetchone()


def update(conn, user_id: int, task_id: int, **fields) -> bool:
    allowed = {"course_id", "title", "due_date", "importance", "effort_hours", "hours_done", "status"}
    cols = [k for k in fields if k in allowed]
    if not cols:
        return False
    sql = "UPDATE tasks SET " + ", ".join(f"{c} = ?" for c in cols) + " WHERE id = ? AND user_id = ?"
    cur = conn.execute(sql, [fields[c] for c in cols] + [task_id, user_id])
    conn.commit()
    return cur.rowcount > 0


def delete(conn, user_id: int, task_id: int) -> bool:
    cur = conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
    conn.commit()
    return cur.rowcount > 0


# ---- dependencies (edges are only visible through the owner's tasks) ----
def all_edges(conn, user_id: int) -> list[tuple[int, int]]:
    rows = conn.execute(
        "SELECT d.task_id, d.prerequisite_id FROM task_dependencies d "
        "JOIN tasks t ON t.id = d.task_id WHERE t.user_id = ?", (user_id,)
    ).fetchall()
    return [(r["task_id"], r["prerequisite_id"]) for r in rows]


def prerequisites_of(conn, user_id: int, task_id: int):
    return conn.execute(
        "SELECT p.* FROM task_dependencies d JOIN tasks p ON p.id = d.prerequisite_id "
        "JOIN tasks t ON t.id = d.task_id WHERE d.task_id = ? AND t.user_id = ? AND p.user_id = ?",
        (task_id, user_id, user_id),
    ).fetchall()


def dependents_of(conn, user_id: int, task_id: int):
    return conn.execute(
        "SELECT t.* FROM task_dependencies d JOIN tasks t ON t.id = d.task_id "
        "JOIN tasks p ON p.id = d.prerequisite_id WHERE d.prerequisite_id = ? AND t.user_id = ? AND p.user_id = ?",
        (task_id, user_id, user_id),
    ).fetchall()


def add_edge(conn, task_id: int, prerequisite_id: int) -> None:
    conn.execute("INSERT OR IGNORE INTO task_dependencies (task_id, prerequisite_id) VALUES (?,?)",
                 (task_id, prerequisite_id))
    conn.commit()


def remove_edge(conn, user_id: int, task_id: int, prerequisite_id: int) -> bool:
    cur = conn.execute(
        "DELETE FROM task_dependencies WHERE task_id = ? AND prerequisite_id = ? "
        "AND task_id IN (SELECT id FROM tasks WHERE user_id = ?)",
        (task_id, prerequisite_id, user_id),
    )
    conn.commit()
    return cur.rowcount > 0
