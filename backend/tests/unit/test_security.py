from datetime import timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.exceptions import InvalidTokenException, TokenExpiredException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)


def test_password_hashing_and_verification():
    raw_password = "StrongPassword123!"
    hashed = get_password_hash(raw_password)

    assert hashed != raw_password
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False


def test_create_and_decode_access_token_happy_path():
    token = create_access_token(subject="42")
    payload = decode_token(token, expected_type="access")

    assert payload["sub"] == "42"
    assert payload["type"] == "access"
    assert "iat" in payload
    assert "exp" in payload


def test_create_and_decode_refresh_token_happy_path():
    token = create_refresh_token(subject="42")
    payload = decode_token(token, expected_type="refresh")

    assert payload["sub"] == "42"
    assert payload["type"] == "refresh"
    assert "iat" in payload
    assert "exp" in payload


def test_decode_expired_access_token_raises():
    token = create_access_token(subject="42", expire_delta=timedelta(seconds=-1))

    with pytest.raises(TokenExpiredException):
        decode_token(token, expected_type="access")


def test_decode_expired_refresh_token_raises():
    token = create_refresh_token(subject="42", expire_delta=timedelta(seconds=-1))

    with pytest.raises(TokenExpiredException):
        decode_token(token, expected_type="refresh")


def test_decode_invalid_token_raises():
    with pytest.raises(InvalidTokenException):
        decode_token("not.a.valid.jwt", expected_type="access")


def test_decode_token_with_wrong_signature_raises():
    bad_token = jwt.encode(
        payload={"sub": "42", "type": "access"},
        key="wrong-secret-key-that-is-definitely-not-configured",
        algorithm=settings.algorithm,
    )

    with pytest.raises(InvalidTokenException):
        decode_token(bad_token, expected_type="access")


def test_decode_token_wrong_type_raises():
    access_token = create_access_token(subject="42")
    refresh_token = create_refresh_token(subject="42")

    with pytest.raises(InvalidTokenException):
        decode_token(access_token, expected_type="refresh")

    with pytest.raises(InvalidTokenException):
        decode_token(refresh_token, expected_type="access")
