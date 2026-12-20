"""Thin HTTP client for the FastAPI backend. All authorization is enforced server-side."""
from __future__ import annotations

import base64
import json
import os
import time
from contextlib import contextmanager

import requests
import streamlit as st

BASE_URL = os.environ.get("PLANNER_API_URL", "http://127.0.0.1:8000")


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status, self.detail = status, detail


class SessionExpired(ApiError):
    pass


def _headers() -> dict:
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def request(method: str, path: str, **kwargs):
    try:
        r = requests.request(method, BASE_URL + path, headers=_headers(), timeout=20, **kwargs)
    except requests.RequestException:
        raise ApiError(0, "Cannot reach the planner service. Start the backend and try again.")
    if r.status_code == 204:
        return None
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code == 401 and st.session_state.get("token"):
        raise SessionExpired(401, body.get("detail", "Session expired"))
    if r.status_code >= 400:
        raise ApiError(r.status_code, body.get("detail", f"Request failed ({r.status_code})"))
    return body


def get(path, **kw):
    return request("GET", path, **kw)


def post(path, json=None, **kw):
    return request("POST", path, json=json, **kw)


def put(path, json=None, **kw):
    return request("PUT", path, json=json, **kw)


def delete(path, **kw):
    return request("DELETE", path, **kw)


def token_expired(token: str | None) -> bool:
    """Client-side convenience check of the 'exp' claim (the server remains the authority)."""
    if not token:
        return False
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload))["exp"] <= time.time()
    except Exception:
        return True


def logout(message: str | None = None) -> None:
    """FR-11: clear the locally held token and user; hiding a page is NOT logout."""
    for key in ("token", "user", "schedule", "edit_task_id"):
        st.session_state.pop(key, None)
    if message:
        st.session_state["flash"] = message


@contextmanager
def guard():
    """Show friendly errors; expired/invalid tokens send the user back to the login page."""
    try:
        yield
    except SessionExpired:
        logout("Your session has expired. Please sign in again.")
        st.rerun()
    except ApiError as exc:
        st.error(exc.detail)
