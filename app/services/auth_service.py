"""FR-08 / FR-09: registration, login, token-based identity and authorization helpers."""
from __future__ import annotations

import re
import sqlite3

from app.core.errors import Conflict, Forbidden, Unauthorized, ValidationFailed
from app.core.security import TokenError, create_access_token, decode_access_token, hash_password, verify_password
from app.repositories import user_repo

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_registration(username: str, email: str, password: str, full_name: str = "") -> None:
    if not USERNAME_RE.match(username or ""):
        raise ValidationFailed("Username must be 3-30 characters: letters, digits, '_' or '.'.")
    if not EMAIL_RE.match(email or "") or len(email) > 120:
        raise ValidationFailed("Enter a valid email address.")
    if not password or len(password) < 8:
        raise ValidationFailed("Password must be at least 8 characters.")
    if len(password.encode("utf-8")) > 72:
        raise ValidationFailed("Password must be at most 72 bytes.")
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        raise ValidationFailed("Password must contain at least one letter and one digit.")
    if len(full_name or "") > 80:
        raise ValidationFailed("Full name is too long (max 80 characters).")


def register(conn: sqlite3.Connection, username: str, email: str, password: str,
             full_name: str = "", role: str = "student") -> int:
    username, email = (username or "").strip(), (email or "").strip()
    validate_registration(username, email, password, full_name)
    if user_repo.get_by_username(conn, username):
        raise Conflict("That username is already taken.")
    if user_repo.get_by_email(conn, email):
        raise Conflict("An account with that email already exists.")
    return user_repo.create(conn, username, email, (full_name or "").strip(), hash_password(password), role)


def login(conn: sqlite3.Connection, username: str, password: str) -> dict:
    user = user_repo.get_by_username(conn, (username or "").strip())
    # Same message for unknown user / wrong password (no account enumeration).
    if not user or not verify_password(password or "", user["password_hash"]):
        raise Unauthorized("Incorrect username or password.")
    if not user["is_active"]:
        raise Forbidden("This account has been deactivated.")
    token = create_access_token(user["id"], user["role"])
    return {"access_token": token, "token_type": "bearer", "role": user["role"],
            "user_id": user["id"], "username": user["username"]}


def authenticate_token(conn: sqlite3.Connection, token: str | None) -> sqlite3.Row:
    """Validate JWT then load the *current* user (role/active flag come from the DB)."""
    try:
        payload = decode_access_token(token)
    except TokenError as exc:
        raise Unauthorized(str(exc))
    user = user_repo.get_by_id(conn, int(payload["sub"]))
    if not user or not user["is_active"]:
        raise Unauthorized("Account not found or deactivated.")
    return user


def require_role(user: sqlite3.Row, *roles: str) -> None:
    if user["role"] not in roles:
        raise Forbidden("You do not have permission to perform this action.")
