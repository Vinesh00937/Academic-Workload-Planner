"""Data access for users. Only persistence logic lives here."""
from __future__ import annotations

import sqlite3


def create(conn: sqlite3.Connection, username: str, email: str, full_name: str,
           password_hash: str, role: str = "student") -> int:
    cur = conn.execute(
        "INSERT INTO users (username, email, full_name, password_hash, role) VALUES (?,?,?,?,?)",
        (username, email, full_name, password_hash, role),
    )
    conn.commit()
    return cur.lastrowid


def get_by_id(conn, user_id: int):
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_by_username(conn, username: str):
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def get_by_email(conn, email: str):
    return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def list_all(conn):
    return conn.execute(
        "SELECT id, username, email, full_name, role, is_active, created_at FROM users ORDER BY id"
    ).fetchall()


def set_active(conn, user_id: int, active: bool) -> None:
    conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if active else 0, user_id))
    conn.commit()


def update_preferences(conn, user_id: int, session_hours: float, max_course_hours: float | None) -> None:
    conn.execute(
        "UPDATE users SET session_hours = ?, max_course_hours_per_day = ? WHERE id = ?",
        (session_hours, max_course_hours, user_id),
    )
    conn.commit()


def aggregate_counts(conn) -> dict:
    """Aggregate-only statistics (no private task content) for the admin dashboard."""
    q = lambda sql: conn.execute(sql).fetchone()[0]
    return {
        "users": q("SELECT COUNT(*) FROM users WHERE role = 'student'"),
        "active_users": q("SELECT COUNT(*) FROM users WHERE role = 'student' AND is_active = 1"),
        "courses": q("SELECT COUNT(*) FROM courses"),
        "tasks": q("SELECT COUNT(*) FROM tasks"),
        "completed_tasks": q("SELECT COUNT(*) FROM tasks WHERE status = 'Done'"),
    }
