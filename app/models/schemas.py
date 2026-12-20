"""Pydantic request schemas (input validation at the API boundary)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    username: str = Field(max_length=60)
    email: str = Field(max_length=150)
    password: str = Field(max_length=200)
    full_name: str = Field(default="", max_length=120)


class LoginIn(BaseModel):
    username: str = Field(max_length=60)
    password: str = Field(max_length=200)


class CourseIn(BaseModel):
    name: str
    code: str


class TaskIn(BaseModel):
    course_id: int
    title: str
    due_date: str
    importance: int
    effort_hours: float
    status: str = "Todo"
    hours_done: float = 0.0


class TaskUpdate(BaseModel):
    course_id: int | None = None
    title: str | None = None
    due_date: str | None = None
    importance: int | None = None
    effort_hours: float | None = None
    status: str | None = None
    hours_done: float | None = None


class DependencyIn(BaseModel):
    prerequisite_id: int


class HoursIn(BaseModel):
    hours: float


class PreferencesIn(BaseModel):
    session_hours: float
    max_course_hours_per_day: float | None = None
