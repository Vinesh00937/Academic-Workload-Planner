"""Unit tests - FR-08 / FR-09 authentication, token validation and authorization."""
import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import get_settings
from app.core.errors import Conflict, Forbidden, Unauthorized, ValidationFailed
from app.core.security import (TokenError, create_access_token, decode_access_token, hash_password,
                               verify_password)
from app.repositories import user_repo
from app.services import auth_service


def test_ut_aut_01_password_is_hashed_and_verified():
    h = hash_password("Secret123")
    assert h != "Secret123" and "Secret123" not in h and h.startswith("$2")
    assert verify_password("Secret123", h)
    assert not verify_password("Secret124", h)
    assert hash_password("Secret123") != h                      # salted


def test_ut_aut_02_verify_handles_garbage_hash():
    assert verify_password("x", "not-a-hash") is False


def test_ut_aut_03_register_then_login_succeeds(conn):
    auth_service.register(conn, "carol", "carol@test.local", "Passw0rdTest")
    res = auth_service.login(conn, "carol", "Passw0rdTest")
    assert res["role"] == "student" and res["access_token"]
    assert user_repo.get_by_username(conn, "carol")["password_hash"] != "Passw0rdTest"


def test_ut_aut_04_wrong_password_and_unknown_user_fail_with_same_message(conn):
    auth_service.register(conn, "carol", "carol@test.local", "Passw0rdTest")
    with pytest.raises(Unauthorized) as e1:
        auth_service.login(conn, "carol", "WrongPass1")
    with pytest.raises(Unauthorized) as e2:
        auth_service.login(conn, "nobody", "WrongPass1")
    assert e1.value.message == e2.value.message


@pytest.mark.parametrize("u,e,p", [("ab", "a@b.co", "Passw0rd1"), ("bad name", "a@b.co", "Passw0rd1"),
                                   ("okname", "not-an-email", "Passw0rd1"), ("okname", "a@b.co", "short1"),
                                   ("okname", "a@b.co", "onlyletters"), ("okname", "a@b.co", "12345678"),
                                   ("okname", "a@b.co", "A1" + "x" * 80)])
def test_ut_aut_05_registration_validation(conn, u, e, p):
    with pytest.raises(ValidationFailed):
        auth_service.register(conn, u, e, p)


def test_ut_aut_06_duplicate_username_or_email_rejected(conn):
    auth_service.register(conn, "carol", "carol@test.local", "Passw0rdTest")
    with pytest.raises(Conflict):
        auth_service.register(conn, "CAROL", "other@test.local", "Passw0rdTest")
    with pytest.raises(Conflict):
        auth_service.register(conn, "carol2", "Carol@Test.local", "Passw0rdTest")


def test_ut_aut_07_deactivated_user_cannot_login(conn):
    uid = auth_service.register(conn, "carol", "carol@test.local", "Passw0rdTest")
    user_repo.set_active(conn, uid, False)
    with pytest.raises(Forbidden):
        auth_service.login(conn, "carol", "Passw0rdTest")


def test_ut_jwt_01_claims_and_expiry_are_correct():
    now = datetime.now(timezone.utc)
    payload = decode_access_token(create_access_token(7, "student", expires_minutes=30, now=now))
    assert payload["sub"] == "7" and payload["role"] == "student"
    assert payload["exp"] - payload["iat"] == 30 * 60
    assert abs(payload["iat"] - int(now.timestamp())) <= 1


def test_ut_tok_01_missing_token_rejected():
    for bad in (None, "", "   "):
        with pytest.raises(TokenError) as e:
            decode_access_token(bad)
        assert e.value.reason == "missing"


@pytest.mark.parametrize("bad", ["abc", "a.b.c", "Bearer xyz", "....", "eyJhbGciOiJIUzI1NiJ9.e30.x"])
def test_ut_tok_02_malformed_token_rejected(bad):
    with pytest.raises(TokenError):
        decode_access_token(bad)


def test_ut_tok_03_expired_token_rejected():
    token = create_access_token(1, "student", expires_minutes=1, now=datetime.now(timezone.utc) - timedelta(hours=1))
    with pytest.raises(TokenError) as e:
        decode_access_token(token)
    assert e.value.reason == "expired"


def test_ut_tok_04_invalid_signature_rejected():
    s = get_settings()
    forged = jwt.encode({"sub": "1", "role": "admin", "iat": int(time.time()), "exp": int(time.time()) + 600},
                        "some-other-secret-key-0123456789-abcdefghijkl", algorithm=s.jwt_algorithm)
    with pytest.raises(TokenError):
        decode_access_token(forged)


def test_ut_tok_05_alg_none_and_missing_claims_rejected():
    s = get_settings()
    unsigned = jwt.encode({"sub": "1", "role": "admin", "iat": 1, "exp": int(time.time()) + 600}, None, algorithm="none")
    with pytest.raises(TokenError):
        decode_access_token(unsigned)
    no_role = jwt.encode({"sub": "1", "iat": 1, "exp": int(time.time()) + 600}, s.jwt_secret, algorithm=s.jwt_algorithm)
    with pytest.raises(TokenError):
        decode_access_token(no_role)


def test_ut_tok_06_tampered_payload_rejected():
    token = create_access_token(1, "student")
    head, body, sig = token.split(".")
    other = create_access_token(2, "admin").split(".")[1]
    with pytest.raises(TokenError):
        decode_access_token(".".join([head, other, sig]))


def test_ut_azn_01_role_restriction_enforced(conn):
    uid = auth_service.register(conn, "carol", "carol@test.local", "Passw0rdTest")
    user = user_repo.get_by_id(conn, uid)
    auth_service.require_role(user, "student")
    with pytest.raises(Forbidden):
        auth_service.require_role(user, "admin")


def test_ut_azn_02_token_for_deleted_or_deactivated_user_rejected(conn):
    uid = auth_service.register(conn, "carol", "carol@test.local", "Passw0rdTest")
    token = auth_service.login(conn, "carol", "Passw0rdTest")["access_token"]
    assert auth_service.authenticate_token(conn, token)["id"] == uid
    user_repo.set_active(conn, uid, False)
    with pytest.raises(Unauthorized):
        auth_service.authenticate_token(conn, token)
    with pytest.raises(Unauthorized):
        auth_service.authenticate_token(conn, create_access_token(9999, "student"))
