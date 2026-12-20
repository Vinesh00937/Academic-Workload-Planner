"""Course persistence. EVERY query is scoped by user_id (data isolation, NFR-08)."""
from __future__ import annotations


def create(conn, user_id: int, name: str, code: str) -> int:
    cur = conn.execute("INSERT INTO courses (user_id, name, code) VALUES (?,?,?)", (user_id, name, code))
    conn.commit()
    return cur.lastrowid


def list_for_user(conn, user_id: int):
    return conn.execute("SELECT * FROM courses WHERE user_id = ? ORDER BY code", (user_id,)).fetchall()


def get(conn, user_id: int, course_id: int):
    return conn.execute(
        "SELECT * FROM courses WHERE id = ? AND user_id = ?", (course_id, user_id)
    ).fetchone()


def get_by_code(conn, user_id: int, code: str):
    return conn.execute(
        "SELECT * FROM courses WHERE user_id = ? AND code = ? COLLATE NOCASE", (user_id, code)
    ).fetchone()


def update(conn, user_id: int, course_id: int, name: str, code: str) -> bool:
    cur = conn.execute(
        "UPDATE courses SET name = ?, code = ? WHERE id = ? AND user_id = ?",
        (name, code, course_id, user_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete(conn, user_id: int, course_id: int) -> bool:
    cur = conn.execute("DELETE FROM courses WHERE id = ? AND user_id = ?", (course_id, user_id))
    conn.commit()
    return cur.rowcount > 0
