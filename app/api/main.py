"""FastAPI application: routers are thin and delegate to the service layer."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.deps import get_current_user, require_admin, require_student, today as _today
from app.core.errors import NotFound, ServiceError, ValidationFailed
from app.db.database import get_db, init_db
from app.models import schemas
from app.repositories import user_repo
from app.services import auth_service, task_service

app = FastAPI(title="Academic Workload Planner API", version="1.0.0")


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.exception_handler(ServiceError)
async def service_error_handler(_: Request, exc: ServiceError):
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message}, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    # Short, safe message (no input echo / internals).
    fields = ", ".join(sorted({str(e["loc"][-1]) for e in exc.errors()}))
    return JSONResponse(status_code=422, content={"detail": f"Invalid or missing field(s): {fields}."})


@app.get("/health")
def health():
    return {"status": "ok"}


def _row(r):
    return dict(r) if r is not None else None


def _public_user(u) -> dict:
    return {"id": u["id"], "username": u["username"], "email": u["email"], "full_name": u["full_name"],
            "role": u["role"], "session_hours": u["session_hours"],
            "max_course_hours_per_day": u["max_course_hours_per_day"]}


# ---------------- auth ----------------
@app.post("/auth/register", status_code=201)
def register(body: schemas.RegisterIn, conn=Depends(get_db)):
    uid = auth_service.register(conn, body.username, body.email, body.password, body.full_name)
    return {"id": uid, "username": body.username.strip(), "role": "student"}


@app.post("/auth/login")
def login(body: schemas.LoginIn, conn=Depends(get_db)):
    return auth_service.login(conn, body.username, body.password)


@app.get("/auth/me")
def me(user=Depends(get_current_user)):
    return _public_user(user)


# ---------------- courses ----------------
@app.get("/courses")
def list_courses(user=Depends(require_student), conn=Depends(get_db)):
    from app.repositories import course_repo
    return [dict(r) for r in course_repo.list_for_user(conn, user["id"])]


@app.post("/courses", status_code=201)
def create_course(body: schemas.CourseIn, user=Depends(require_student), conn=Depends(get_db)):
    return _row(task_service.create_course(conn, user["id"], body.name, body.code))


@app.put("/courses/{course_id}")
def update_course(course_id: int, body: schemas.CourseIn, user=Depends(require_student), conn=Depends(get_db)):
    return _row(task_service.update_course(conn, user["id"], course_id, body.name, body.code))


@app.delete("/courses/{course_id}", status_code=204)
def delete_course(course_id: int, user=Depends(require_student), conn=Depends(get_db)):
    task_service.delete_course(conn, user["id"], course_id)


# ---------------- tasks ----------------
@app.get("/tasks")
def list_tasks(user=Depends(require_student), conn=Depends(get_db), today: date = Depends(_today)):
    """All tasks, ranked by priority (SAPI), highest first."""
    return task_service.ranked_tasks(conn, user["id"], today)


@app.post("/tasks", status_code=201)
def create_task(body: schemas.TaskIn, user=Depends(require_student), conn=Depends(get_db),
                today: date = Depends(_today)):
    row = task_service.create_task(conn, user["id"], body.course_id, body.title, body.due_date,
                                   body.importance, body.effort_hours, body.status, body.hours_done)
    return _ranked_one(conn, user["id"], row["id"], today)


def _ranked_one(conn, user_id, task_id, today):
    for t in task_service.ranked_tasks(conn, user_id, today):
        if t["id"] == task_id:
            return t
    raise NotFound("Task not found.")


@app.get("/tasks/{task_id}")
def get_task(task_id: int, user=Depends(require_student), conn=Depends(get_db), today: date = Depends(_today)):
    task_service.get_task(conn, user["id"], task_id)
    return _ranked_one(conn, user["id"], task_id, today)


@app.put("/tasks/{task_id}")
def update_task(task_id: int, body: schemas.TaskUpdate, user=Depends(require_student), conn=Depends(get_db),
                today: date = Depends(_today)):
    task_service.update_task(conn, user["id"], task_id, **body.model_dump())
    return _ranked_one(conn, user["id"], task_id, today)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, user=Depends(require_student), conn=Depends(get_db)):
    task_service.delete_task(conn, user["id"], task_id)


# ---------------- dependencies ----------------
@app.get("/dependencies")
def list_dependencies(user=Depends(require_student), conn=Depends(get_db)):
    from app.repositories import task_repo
    return [{"task_id": t, "prerequisite_id": p} for t, p in task_repo.all_edges(conn, user["id"])]


@app.post("/tasks/{task_id}/dependencies", status_code=201)
def add_dependency(task_id: int, body: schemas.DependencyIn, user=Depends(require_student), conn=Depends(get_db)):
    task_service.add_dependency(conn, user["id"], task_id, body.prerequisite_id)
    return {"task_id": task_id, "prerequisite_id": body.prerequisite_id}


@app.delete("/tasks/{task_id}/dependencies/{prerequisite_id}", status_code=204)
def remove_dependency(task_id: int, prerequisite_id: int, user=Depends(require_student), conn=Depends(get_db)):
    task_service.remove_dependency(conn, user["id"], task_id, prerequisite_id)


# ---------------- planning ----------------
@app.get("/workload")
def workload(start: date | None = None, end: date | None = None, user=Depends(require_student),
             conn=Depends(get_db), today: date = Depends(_today)):
    start = start or today
    end = end or start + timedelta(days=6)
    return task_service.workload(conn, user["id"], today, start, end)


@app.get("/conflicts")
def conflicts(user=Depends(require_student), conn=Depends(get_db), today: date = Depends(_today)):
    return task_service.conflicts(conn, user["id"], today)


@app.get("/analytics")
def analytics(user=Depends(require_student), conn=Depends(get_db), today: date = Depends(_today)):
    return task_service.analytics(conn, user["id"], today)


@app.post("/schedule")
def schedule(user=Depends(require_student), conn=Depends(get_db), today: date = Depends(_today)):
    return task_service.schedule(conn, user["id"], today)


# ---------------- availability & preferences ----------------
@app.get("/availability")
def get_availability(user=Depends(require_student), conn=Depends(get_db)):
    return task_service.get_availability(conn, user["id"])


@app.put("/availability/weekday/{weekday}")
def set_weekday(weekday: int, body: schemas.HoursIn, user=Depends(require_student), conn=Depends(get_db)):
    task_service.set_weekday_hours(conn, user["id"], weekday, body.hours)
    return {"weekday": weekday, "hours": body.hours}


@app.put("/availability/date/{day}")
def set_date(day: str, body: schemas.HoursIn, user=Depends(require_student), conn=Depends(get_db)):
    task_service.set_date_hours(conn, user["id"], day, body.hours)
    return {"day": day, "hours": body.hours}


@app.delete("/availability/date/{day}", status_code=204)
def clear_date(day: str, user=Depends(require_student), conn=Depends(get_db)):
    task_service.clear_date_hours(conn, user["id"], day)


@app.put("/preferences")
def set_preferences(body: schemas.PreferencesIn, user=Depends(require_student), conn=Depends(get_db)):
    task_service.set_preferences(conn, user["id"], body.session_hours, body.max_course_hours_per_day)
    return {"session_hours": body.session_hours, "max_course_hours_per_day": body.max_course_hours_per_day}


# ---------------- admin (aggregate data only, never task contents) ----------------
@app.get("/admin/users")
def admin_users(user=Depends(require_admin), conn=Depends(get_db)):
    return [dict(r) for r in user_repo.list_all(conn)]


@app.get("/admin/stats")
def admin_stats(user=Depends(require_admin), conn=Depends(get_db)):
    return user_repo.aggregate_counts(conn)


@app.post("/admin/users/{user_id}/deactivate")
def admin_deactivate(user_id: int, user=Depends(require_admin), conn=Depends(get_db)):
    return _set_active(conn, user, user_id, False)


@app.post("/admin/users/{user_id}/activate")
def admin_activate(user_id: int, user=Depends(require_admin), conn=Depends(get_db)):
    return _set_active(conn, user, user_id, True)


def _set_active(conn, admin, user_id: int, active: bool):
    target = user_repo.get_by_id(conn, user_id)
    if not target:
        raise NotFound("User not found.")
    if target["id"] == admin["id"]:
        raise ValidationFailed("You cannot change your own account status.")
    user_repo.set_active(conn, user_id, active)
    return {"id": user_id, "is_active": active}
