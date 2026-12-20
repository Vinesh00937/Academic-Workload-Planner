"""Integration tests - authentication, JWT handling and access control through the HTTP API."""
import time
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from app.core.security import create_access_token
from tests.conftest import PASSWORD, make_course, register_and_login


def test_it_aut_01_register_login_jwt_and_protected_access(client):
    r = client.post("/auth/register", json={"username": "dana", "email": "dana@test.local", "password": PASSWORD})
    assert r.status_code == 201
    r = client.post("/auth/login", json={"username": "dana", "password": PASSWORD})
    assert r.status_code == 200
    token = r.json()["access_token"]
    claims = jwt.decode(token, options={"verify_signature": False})
    assert {"sub", "role", "iat", "exp"} <= set(claims)
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["username"] == "dana"
    assert "password_hash" not in me.text
    assert client.get("/courses", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_it_aut_02_duplicate_registration_and_bad_login(client):
    register_and_login(client, "dana")
    dup = client.post("/auth/register", json={"username": "dana", "email": "x@test.local", "password": PASSWORD})
    assert dup.status_code == 409
    bad = client.post("/auth/login", json={"username": "dana", "password": "WrongPass1"})
    assert bad.status_code == 401 and "dana" not in bad.text
    weak = client.post("/auth/register", json={"username": "erin", "email": "e@test.local", "password": "abc"})
    assert weak.status_code == 422
    assert client.post("/auth/register", json={"username": "erin"}).status_code == 422


def test_it_aut_03_no_token_is_denied_on_every_protected_route(client):
    for method, path in [("get", "/courses"), ("get", "/tasks"), ("post", "/schedule"), ("get", "/analytics"),
                         ("get", "/conflicts"), ("get", "/workload"), ("get", "/availability"),
                         ("get", "/auth/me"), ("get", "/admin/users")]:
        r = getattr(client, method)(path)
        assert r.status_code == 401, (method, path, r.status_code)


def test_it_aut_04_expired_token_denied(client, user_a):
    expired = create_access_token(1, "student", expires_minutes=1, now=datetime.now(timezone.utc) - timedelta(hours=2))
    r = client.get("/courses", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401 and "expired" in r.json()["detail"].lower()


def test_it_aut_05_tampered_and_forged_tokens_denied(client, user_a):
    good = user_a["Authorization"].split(" ")[1]
    head, body, sig = good.split(".")
    tampered = ".".join([head, body[:-2] + ("AA" if not body.endswith("AA") else "BB"), sig])
    assert client.get("/courses", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401
    forged = jwt.encode({"sub": "1", "role": "admin", "iat": int(time.time()), "exp": int(time.time()) + 600},
                        "attacker-secret-0123456789-abcdefghijklmnop", algorithm="HS256")
    assert client.get("/admin/users", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    assert "Traceback" not in client.get("/courses", headers={"Authorization": f"Bearer {tampered}"}).text


def test_it_aut_06_malformed_authorization_header_denied(client):
    for value in ["garbage", "Basic abc", "Bearer", "Bearer a.b.c", "Bearer "]:
        r = client.get("/courses", headers={"Authorization": value})
        assert r.status_code == 401, value


def test_it_azn_01_student_cannot_use_admin_endpoints(client, user_a):
    assert client.get("/admin/users", headers=user_a).status_code == 403
    assert client.get("/admin/stats", headers=user_a).status_code == 403
    assert client.post("/admin/users/1/deactivate", headers=user_a).status_code == 403


def test_it_azn_02_admin_sees_aggregates_only_and_cannot_read_student_data(client, conn, user_a):
    from app.repositories import user_repo
    from app.core.security import hash_password
    user_repo.create(conn, "root", "root@test.local", "Root", hash_password("Admin12345"), "admin")
    token = client.post("/auth/login", json={"username": "root", "password": "Admin12345"}).json()["access_token"]
    admin = {"Authorization": f"Bearer {token}"}
    make_course(client, user_a)
    stats = client.get("/admin/stats", headers=admin).json()
    assert stats["users"] == 1 and stats["courses"] == 1
    users = client.get("/admin/users", headers=admin)
    assert users.status_code == 200 and "password_hash" not in users.text
    assert client.get("/courses", headers=admin).status_code == 403
    assert client.get("/tasks", headers=admin).status_code == 403


def test_it_azn_03_admin_can_deactivate_user_and_token_stops_working(client, conn, user_a):
    from app.repositories import user_repo
    from app.core.security import hash_password
    user_repo.create(conn, "root", "root@test.local", "Root", hash_password("Admin12345"), "admin")
    admin = {"Authorization": "Bearer " + client.post("/auth/login", json={"username": "root", "password": "Admin12345"}).json()["access_token"]}
    uid = client.get("/auth/me", headers=user_a).json()["id"]
    assert client.post(f"/admin/users/{uid}/deactivate", headers=admin).status_code == 200
    assert client.get("/courses", headers=user_a).status_code == 401
    assert client.post("/auth/login", json={"username": "alice", "password": PASSWORD}).status_code == 403
    admin_id = client.get("/auth/me", headers=admin).json()["id"]
    assert client.post(f"/admin/users/{admin_id}/deactivate", headers=admin).status_code == 422
