"""Password hashing and JWT helpers (FR-08, FR-09)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings


class TokenError(Exception):
    """Raised for any missing / malformed / expired / invalid token."""

    def __init__(self, message: str, reason: str = "invalid"):
        super().__init__(message)
        self.reason = reason


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, role: str, expires_minutes: int | None = None,
                        now: datetime | None = None) -> str:
    """Claims: sub (user id), role, iat (issued at), exp (expiry)."""
    s = get_settings()
    now = now or datetime.now(timezone.utc)
    minutes = s.jwt_expire_minutes if expires_minutes is None else expires_minutes
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=minutes)).timestamp()),
    }
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algorithm)


def decode_access_token(token: str | None) -> dict:
    """Validate signature + expiry. Never leaks internals; raises TokenError."""
    if not token or not isinstance(token, str) or not token.strip():
        raise TokenError("Missing token", "missing")
    s = get_settings()
    try:
        payload = jwt.decode(
            token, s.jwt_secret, algorithms=[s.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "role"]},
        )
    except jwt.ExpiredSignatureError:
        raise TokenError("Token has expired", "expired")
    except jwt.DecodeError:
        raise TokenError("Malformed token", "malformed")
    except jwt.InvalidTokenError:
        raise TokenError("Invalid token", "invalid")
    try:
        int(payload["sub"])
    except (ValueError, TypeError):
        raise TokenError("Invalid token subject", "invalid")
    return payload
