"""Availability (study hours) persistence, scoped by user_id."""
from __future__ import annotations


def weekday_map(conn, user_id: int) -> dict[int, float]:
    rows = conn.execute("SELECT weekday, hours FROM weekday_availability WHERE user_id = ?", (user_id,)).fetchall()
    return {r["weekday"]: r["hours"] for r in rows}


def date_map(conn, user_id: int) -> dict[str, float]:
    rows = conn.execute("SELECT day, hours FROM date_availability WHERE user_id = ?", (user_id,)).fetchall()
    return {r["day"]: r["hours"] for r in rows}


def set_weekday(conn, user_id: int, weekday: int, hours: float) -> None:
    conn.execute(
        "INSERT INTO weekday_availability (user_id, weekday, hours) VALUES (?,?,?) "
        "ON CONFLICT(user_id, weekday) DO UPDATE SET hours = excluded.hours",
        (user_id, weekday, hours),
    )
    conn.commit()


def set_date(conn, user_id: int, day: str, hours: float) -> None:
    conn.execute(
        "INSERT INTO date_availability (user_id, day, hours) VALUES (?,?,?) "
        "ON CONFLICT(user_id, day) DO UPDATE SET hours = excluded.hours",
        (user_id, day, hours),
    )
    conn.commit()


def delete_date(conn, user_id: int, day: str) -> bool:
    cur = conn.execute("DELETE FROM date_availability WHERE user_id = ? AND day = ?", (user_id, day))
    conn.commit()
    return cur.rowcount > 0
