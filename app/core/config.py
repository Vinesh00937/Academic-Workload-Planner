"""Central configuration. Values are read lazily so tests can override env vars."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ---- SAPI (Slack-Adjusted Priority Index) constants: see docs/SDS.md section 6 ----
SAPI_SIGMOID_STEEPNESS = 0.9    # k   : how sharply urgency rises as slack shrinks
SAPI_IMPORTANCE_BASE = 0.4      # a   : W = a + b * I
SAPI_IMPORTANCE_STEP = 0.15     # b
SAPI_EFFORT_GAIN = 0.12         # g   : F = 1 + g * ln(1 + E)
SAPI_DEPENDENCY_STEP = 0.10     # d   : B = 1 + d * min(blocked, cap)
SAPI_DEPENDENCY_CAP = 5
SAPI_MIN_CAPACITY = 0.5         # floor for average daily capacity (hours)
SAPI_LABELS = ((75.0, "Critical"), (50.0, "High"), (25.0, "Medium"), (0.0, "Low"))

# ---- Conflict detection ----
CLUSTER_WINDOW_HOURS = 48       # 48 h == 2 calendar days between due dates
CLUSTER_MIN_TASKS = 3

# ---- Scheduling ----
SCHEDULE_MAX_HORIZON_DAYS = 180
DEFAULT_SESSION_HOURS = 2.0

# ---- Validation ----
IMPORTANCE_MIN, IMPORTANCE_MAX = 1, 5
MAX_EFFORT_HOURS = 500.0
MAX_DAILY_HOURS = 24.0


@dataclass(frozen=True)
class Settings:
    db_path: str
    jwt_secret: str
    jwt_algorithm: str
    jwt_expire_minutes: int


def _load_secret() -> str:
    env = os.environ.get("JWT_SECRET")
    if env:
        return env
    path = ROOT / ".jwt_secret"
    if path.exists():
        return path.read_text().strip()
    value = secrets.token_urlsafe(48)
    path.write_text(value)
    return value


def get_settings() -> Settings:
    return Settings(
        db_path=os.environ.get("PLANNER_DB", str(ROOT / "planner.db")),
        jwt_secret=_load_secret(),
        jwt_algorithm="HS256",
        jwt_expire_minutes=int(os.environ.get("JWT_EXPIRE_MINUTES", "60")),
    )
