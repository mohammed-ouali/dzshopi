from datetime import timedelta

import pytest
from fastapi.security import HTTPAuthorizationCredentials
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InvalidTokenException, TokenExpiredException
from app.core.security import create_access_token, create_refresh_token
from app.modules.auth.dependencies import get_current_user, get_optional_user
from app.modules.auth.schemas import TokenResponse
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserResponse
from tests.helpers import assert_problem_details, user_payload

AUTH_URL = "/api/v1/auth"
USERS_URL = "/api/v1/users"


@pytest.mark.asyncio
async def test_register_happy_path(client: AsyncClient):
    response = await client.post(
        f"{AUTH_URL}/register",
        json=user_payload(email="alice@example.com", first_name="  Alice  ", last_name="  Smith  "),
    )
    assert response.status_code == 201
    data = response.json()
    assert "password_hash" not in data
    user = UserResponse.model_validate(data)
    assert user.email == "alice@example.com"
    assert user.first_name == "Alice"
    assert user.last_name == "Smith"
    assert user.is_active is True


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_409(client: AsyncClient):
    payload = user_payload(email="alice@example.com")
    first = await client.post(f"{AUTH_URL}/register", json=payload)
    assert first.status_code == 201

    duplicate = await client.post(f"{AUTH_URL}/register", json=payload)
    assert_problem_details(
        duplicate,
        status_code=409,
        title="Email Already Exists",
        instance=f"{AUTH_URL}/register",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_register_invalid_payload_returns_422(client: AsyncClient):
    bad_email = await client.post(
        f"{AUTH_URL}/register",
        json=user_payload(email="not-an-email"),
    )
    assert_problem_details(
        bad_email,
        status_code=422,
        title="Validation Error",
        instance=f"{AUTH_URL}/register",
        has_invalid_params=True,
    )

    short_pw = await client.post(
        f"{AUTH_URL}/register",
        json=user_payload(email="alice@example.com", password="short"),
    )
    assert_problem_details(
        short_pw,
        status_code=422,
        title="Validation Error",
        instance=f"{AUTH_URL}/register",
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_login_happy_path(client: AsyncClient, create_user):
    await create_user(email="alice@example.com", password="Password123!")

    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert response.status_code == 200
    tokens = TokenResponse.model_validate(response.json())
    assert tokens.access_token
    assert tokens.refresh_token
    assert tokens.token_type == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_credentials_returns_401(client: AsyncClient, create_user):
    await create_user(email="alice@example.com", password="Password123!")

    wrong_pw = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert_problem_details(
        wrong_pw,
        status_code=401,
        title="Invalid Credentials",
        instance=f"{AUTH_URL}/login",
        has_invalid_params=False,
    )

    wrong_email = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "nonexistent@example.com", "password": "Password123!"},
    )
    assert_problem_details(
        wrong_email,
        status_code=401,
        title="Invalid Credentials",
        instance=f"{AUTH_URL}/login",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_login_invalid_payload_returns_422(client: AsyncClient):
    bad_email = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "invalid-email", "password": "Password123!"},
    )
    assert_problem_details(
        bad_email,
        status_code=422,
        title="Validation Error",
        instance=f"{AUTH_URL}/login",
        has_invalid_params=True,
    )

    empty_pw = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": ""},
    )
    assert_problem_details(
        empty_pw,
        status_code=422,
        title="Validation Error",
        instance=f"{AUTH_URL}/login",
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_login_inactive_user_returns_401(client: AsyncClient, create_user):
    user = await create_user(email="alice@example.com", password="Password123!")
    deactivated = await client.delete(f"{USERS_URL}/{user.id}")
    assert deactivated.status_code == 204

    response = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert_problem_details(
        response,
        status_code=401,
        title="Invalid Credentials",
        instance=f"{AUTH_URL}/login",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_refresh_happy_path(client: AsyncClient, create_user):
    await create_user(email="alice@example.com", password="Password123!")
    login_resp = await client.post(
        f"{AUTH_URL}/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    refresh_token = TokenResponse.model_validate(login_resp.json()).refresh_token

    refresh_resp = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_resp.status_code == 200
    tokens = TokenResponse.model_validate(refresh_resp.json())
    assert tokens.access_token
    assert tokens.refresh_token
    assert tokens.token_type == "bearer"


@pytest.mark.asyncio
async def test_refresh_invalid_or_expired_tokens_return_401(client: AsyncClient, create_user):
    user = await create_user(email="alice@example.com", password="Password123!")

    expired_refresh = create_refresh_token(
        subject=str(user.id),
        expire_delta=timedelta(seconds=-1),
    )
    expired_resp = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": expired_refresh},
    )
    assert_problem_details(
        expired_resp,
        status_code=401,
        title="Token Expired",
        instance=f"{AUTH_URL}/refresh",
        has_invalid_params=False,
    )

    invalid_resp = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": "invalid.token.value"},
    )
    assert_problem_details(
        invalid_resp,
        status_code=401,
        title="Invalid Token",
        instance=f"{AUTH_URL}/refresh",
        has_invalid_params=False,
    )

    access_token = create_access_token(subject=str(user.id))
    wrong_type_resp = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": access_token},
    )
    assert_problem_details(
        wrong_type_resp,
        status_code=401,
        title="Invalid Token",
        instance=f"{AUTH_URL}/refresh",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_refresh_inactive_user_and_empty_payload(client: AsyncClient, create_user):
    user = await create_user(email="alice@example.com", password="Password123!")
    refresh_token = create_refresh_token(subject=str(user.id))
    await client.delete(f"{USERS_URL}/{user.id}")

    inactive_resp = await client.post(
        f"{AUTH_URL}/refresh",
        json={"refresh_token": refresh_token},
    )
    assert_problem_details(
        inactive_resp,
        status_code=401,
        title="Invalid Token",
        instance=f"{AUTH_URL}/refresh",
        has_invalid_params=False,
    )

    empty_resp = await client.post(f"{AUTH_URL}/refresh", json={"refresh_token": ""})
    assert_problem_details(
        empty_resp,
        status_code=422,
        title="Validation Error",
        instance=f"{AUTH_URL}/refresh",
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_auth_dependencies_resolve_and_reject_tokens(
    create_user,
    client: AsyncClient,
    db_session: AsyncSession,
):
    user = await create_user(email="alice@example.com")
    repo = UserRepository(db_session)

    assert await get_optional_user(credentials=None, user_repository=repo) is None

    with pytest.raises(InvalidTokenException):
        await get_current_user(credentials=None, user_repository=repo)

    valid_token = create_access_token(subject=str(user.id))
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=valid_token)
    resolved = await get_current_user(credentials=creds, user_repository=repo)
    assert resolved.id == user.id
    resolved_opt = await get_optional_user(credentials=creds, user_repository=repo)
    assert resolved_opt is not None and resolved_opt.id == user.id

    expired_token = create_access_token(subject=str(user.id), expire_delta=timedelta(seconds=-1))
    with pytest.raises(TokenExpiredException):
        await get_current_user(
            credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=expired_token),
            user_repository=repo,
        )

    for bad_token in (
        "bad.jwt.token",
        create_access_token(subject=""),
        create_access_token(subject="not-an-int"),
        create_access_token(subject="999999"),
    ):
        with pytest.raises(InvalidTokenException):
            await get_current_user(
                credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=bad_token),
                user_repository=repo,
            )

    await client.delete(f"{USERS_URL}/{user.id}")
    with pytest.raises(InvalidTokenException):
        await get_current_user(credentials=creds, user_repository=repo)
