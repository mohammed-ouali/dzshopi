from datetime import timedelta

import pytest
from fastapi.security import HTTPAuthorizationCredentials
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InvalidTokenException, TokenExpiredException
from app.core.security import create_access_token, create_refresh_token
from app.modules.auth.dependencies import get_current_user, get_optional_user
from app.modules.users.repository import UserRepository

AUTH_URL = "/api/v1/auth"
USERS_URL = "/api/v1/users"


def _user_payload(
    email: str = "alice@example.com",
    password: str = "Password123!",
    first_name: str = "Alice",
    last_name: str = "Smith",
) -> dict:
    return {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "password": password,
    }


@pytest.mark.asyncio
async def test_register_happy_path(client: AsyncClient):
    response = await client.post(f"{AUTH_URL}/register", json=_user_payload())
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["first_name"] == "Alice"
    assert data["last_name"] == "Smith"
    assert data["is_active"] is True
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_409(client: AsyncClient):
    first = await client.post(f"{AUTH_URL}/register", json=_user_payload())
    assert first.status_code == 201

    duplicate = await client.post(f"{AUTH_URL}/register", json=_user_payload())
    assert duplicate.status_code == 409
    assert duplicate.headers["content-type"] == "application/problem+json"


@pytest.mark.asyncio
async def test_register_invalid_email_format_returns_422(client: AsyncClient):
    response = await client.post(
        f"{AUTH_URL}/register",
        json=_user_payload(email="not-an-email"),
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_happy_path(client: AsyncClient):
    await client.post(f"{AUTH_URL}/register", json=_user_payload())

    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(client: AsyncClient):
    await client.post(f"{AUTH_URL}/register", json=_user_payload())

    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"


@pytest.mark.asyncio
async def test_login_wrong_email_returns_401(client: AsyncClient):
    await client.post(f"{AUTH_URL}/register", json=_user_payload())

    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "nonexistent@example.com", "password": "Password123!"},
    )
    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"


@pytest.mark.asyncio
async def test_login_invalid_email_format_returns_422(client: AsyncClient):
    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "invalid-email", "password": "Password123!"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_inactive_user_returns_401(client: AsyncClient):
    created = await client.post(f"{AUTH_URL}/register", json=_user_payload())
    user_id = created.json()["id"]

    deactivated = await client.delete(f"{USERS_URL}/{user_id}")
    assert deactivated.status_code == 204

    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_happy_path(client: AsyncClient):
    await client.post(f"{AUTH_URL}/register", json=_user_payload())
    login_resp = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    refresh_resp = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_resp.status_code == 200
    data = refresh_resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_refresh_expired_token_returns_401(client: AsyncClient):
    created = await client.post(f"{AUTH_URL}/register", json=_user_payload())
    user_id = created.json()["id"]
    expired_refresh = create_refresh_token(
        subject=str(user_id),
        expire_delta=timedelta(seconds=-1),
    )

    response = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": expired_refresh},
    )
    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"


@pytest.mark.asyncio
async def test_refresh_invalid_token_returns_401(client: AsyncClient):
    response = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": "invalid.token.value"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_with_access_token_returns_401(client: AsyncClient):
    await client.post(f"{AUTH_URL}/register", json=_user_payload())
    login_resp = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    access_token = login_resp.json()["access_token"]

    response = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": access_token},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_auth_dependencies_resolve_and_reject_tokens(
    client: AsyncClient,
    db_session: AsyncSession,
):
    created = await client.post(f"{AUTH_URL}/register", json=_user_payload())
    user_id = created.json()["id"]
    repo = UserRepository(db_session)

    # Optional user without credentials returns None
    assert await get_optional_user(credentials=None, user_repository=repo) is None

    # Required user without credentials raises InvalidTokenException
    with pytest.raises(InvalidTokenException):
        await get_current_user(credentials=None, user_repository=repo)

    # Valid access token resolves user for both dependencies
    valid_token = create_access_token(subject=str(user_id))
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=valid_token)
    resolved = await get_current_user(credentials=creds, user_repository=repo)
    assert resolved.id == user_id
    resolved_opt = await get_optional_user(credentials=creds, user_repository=repo)
    assert resolved_opt is not None and resolved_opt.id == user_id

    # Expired access token raises TokenExpiredException
    expired_token = create_access_token(
        subject=str(user_id),
        expire_delta=timedelta(seconds=-1),
    )
    expired_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=expired_token)
    with pytest.raises(TokenExpiredException):
        await get_current_user(credentials=expired_creds, user_repository=repo)

    # Invalid token raises InvalidTokenException
    bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad.jwt.token")
    with pytest.raises(InvalidTokenException):
        await get_current_user(credentials=bad_creds, user_repository=repo)
