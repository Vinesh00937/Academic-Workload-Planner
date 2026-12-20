"""FastAPI dependencies: DB connection, current user (JWT), role guard."""
from __future__ import annotations

from datetime import date

from fastapi import Depends, Header

from app.core.errors import Unauthorized
from app.db.database import get_db
from app.services import auth_service


def get_current_user(authorization: str | None = Header(default=None), conn=Depends(get_db)):
    token = None
    if authorization:
        parts = authorization.split(" ", 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise Unauthorized("Malformed Authorization header")
        token = parts[1].strip()
    return auth_service.authenticate_token(conn, token)


def require_admin(user=Depends(get_current_user)):
    auth_service.require_role(user, "admin")
    return user


def require_student(user=Depends(get_current_user)):
    auth_service.require_role(user, "student")
    return user


def today() -> date:
    return date.today()
