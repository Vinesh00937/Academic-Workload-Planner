"""Plain domain objects used by the pure business-logic modules (no DB / web imports)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

EPS = 1e-9
STATUSES = ("Todo", "In Progress", "Done")


@dataclass
class TaskItem:
    id: int
    title: str
    course_id: int
    course_name: str
    due: date
    importance: int
    effort: float
    hours_done: float = 0.0
    status: str = "Todo"

    @property
    def remaining(self) -> float:
        """Remaining estimated effort in hours (0 for completed tasks)."""
        if self.status == "Done":
            return 0.0
        return max(self.effort - self.hours_done, 0.0)


def task_from_row(row) -> TaskItem:
    return TaskItem(
        id=row["id"], title=row["title"], course_id=row["course_id"],
        course_name=row["course_name"] if "course_name" in row.keys() else "",
        due=date.fromisoformat(row["due_date"]), importance=row["importance"],
        effort=row["effort_hours"], hours_done=row["hours_done"], status=row["status"],
    )
