"""Unit tests for core security module."""
import pytest
from datetime import timedelta
from jose import JWTError

from app.core.security import (
    create_access_token, create_refresh_token,
    decode_access_token, decode_refresh_token,
    hash_password, verify_password,
    create_password_reset_token, verify_password_reset_token,
)


def test_hash_and_verify():
    h = hash_password("MyP@ss123")
    assert verify_password("MyP@ss123", h)
    assert not verify_password("wrong", h)


def test_hash_unique_each_time():
    assert hash_password("Same@1") != hash_password("Same@1")


def test_access_token_roundtrip():
    t = create_access_token("uid1", "a@b.com", "admin")
    p = decode_access_token(t)
    assert p["sub"] == "uid1"
    assert p["email"] == "a@b.com"
    assert p["role"] == "admin"


def test_refresh_token_roundtrip():
    t = create_refresh_token("uid2", "b@c.com", "student")
    p = decode_refresh_token(t)
    assert p["sub"] == "uid2"


def test_access_rejects_refresh():
    t = create_access_token("u", "e@e.com", "s")
    with pytest.raises(JWTError):
        decode_refresh_token(t)


def test_refresh_rejects_access():
    t = create_refresh_token("u", "e@e.com", "s")
    with pytest.raises(JWTError):
        decode_access_token(t)


def test_password_reset_token():
    t = create_password_reset_token("r@r.com")
    assert verify_password_reset_token(t) == "r@r.com"


def test_invalid_reset_token():
    assert verify_password_reset_token("bad.token.here") is None
