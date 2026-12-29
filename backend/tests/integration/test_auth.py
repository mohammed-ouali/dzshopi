from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_refresh_token
from app.modules.carts.models import Cart
from app.modules.users.models import User


async def test_register_creates_user_and_cart_and_returns_tokens(
    client: AsyncClient,
    db_session: AsyncSession,
):
    response = await client.post(
        "/api/auth/register",
        json={
            "first_name": "Sara",
            "last_name": "Ali",
            "email": "sara@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]

    user = (
        await db_session.execute(select(User).where(User.email == "sara@example.com"))
    ).scalar_one()
    cart = (
        await db_session.execute(select(Cart).where(Cart.user_id == user.id))
    ).scalar_one_or_none()
    assert cart is not None
    assert user.is_active is True
    assert user.is_admin is False


async def test_register_duplicate_email_returns_409(client: AsyncClient, make_user):
    await make_user(email="dup@example.com")
    response = await client.post(
        "/api/auth/register",
        json={
            "first_name": "Dup",
            "last_name": "User",
            "email": "dup@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["status"] == 409


async def test_login_success_and_invalid_credentials(client: AsyncClient, make_user):
    await make_user(email="login@example.com", password="CorrectPassword123!")

    ok = await client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "CorrectPassword123!"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]
    assert ok.json()["refresh_token"]

    bad_pw = await client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "WrongPassword!"},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.headers["www-authenticate"] == "Bearer"

    unknown = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "CorrectPassword123!"},
    )
    assert unknown.status_code == 401


async def test_login_inactive_user_rejected(client: AsyncClient, make_user):
    await make_user(email="inactive@example.com", password="Password123!", is_active=False)
    response = await client.post(
        "/api/auth/login",
        json={"email": "inactive@example.com", "password": "Password123!"},
    )
    assert response.status_code == 401


async def test_refresh_token_rotation_prevents_reuse(client: AsyncClient, make_user):
    user = await make_user(email="rot@example.com")
    refresh_token = create_refresh_token(subject=str(user.id))

    first = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert first.status_code == 200
    new_access = first.json()["access_token"]
    new_refresh = first.json()["refresh_token"]
    assert new_access
    assert new_refresh != refresh_token

    # Reusing the old refresh token must fail
    reuse = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse.status_code == 401
    assert "already been used" in reuse.json()["detail"].lower()


async def test_refresh_with_expired_or_access_token_fails(client: AsyncClient, make_user):
    user = await make_user(email="exp@example.com")
    expired_refresh = create_refresh_token(subject=str(user.id), expire_delta=timedelta(seconds=-1))
    access_token = create_access_token(subject=str(user.id))

    exp_resp = await client.post("/api/auth/refresh", json={"refresh_token": expired_refresh})
    assert exp_resp.status_code == 401

    wrong_type = await client.post("/api/auth/refresh", json={"refresh_token": access_token})
    assert wrong_type.status_code == 401


async def test_logout_revokes_access_and_refresh_tokens(client: AsyncClient, make_user):
    await make_user(email="out@example.com", password="Password123!")
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": "out@example.com", "password": "Password123!"},
    )
    access_token = login_resp.json()["access_token"]
    refresh_token = login_resp.json()["refresh_token"]

    logout_resp = await client.post(
        "/api/auth/logout",
        json={"refresh_token": refresh_token},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert logout_resp.status_code == 204

    # Revoked access token rejected on protected endpoint
    me_resp = await client.get(
        "/api/users/profile",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 401

    # Revoked refresh token rejected on refresh
    ref_resp = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_resp.status_code == 401


async def test_forgot_and_reset_password_flow(
    client: AsyncClient,
    make_user,
    mock_email_service,
):
    await make_user(email="reset@example.com", password="OldPassword123!")

    # Unknown email returns 202 without sending email
    anon = await client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"})
    assert anon.status_code == 202
    mock_email_service.send_password_reset_email.assert_not_awaited()

    # Known email returns 202 and schedules reset email
    req = await client.post("/api/auth/forgot-password", json={"email": "reset@example.com"})
    assert req.status_code == 202
    mock_email_service.send_password_reset_email.assert_awaited_once()
    reset_url = mock_email_service.send_password_reset_email.call_args.kwargs["reset_url"]
    token = parse_qs(urlparse(reset_url).query)["token"][0]

    # Reset succeeds
    reset_resp = await client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "NewPassword456!"},
    )
    assert reset_resp.status_code == 204

    # Reusing the same reset token fails with 401
    reuse_resp = await client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "AnotherPassword789!"},
    )
    assert reuse_resp.status_code == 401

    # Old password fails, new password succeeds
    old_login = await client.post(
        "/api/auth/login",
        json={"email": "reset@example.com", "password": "OldPassword123!"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/auth/login",
        json={"email": "reset@example.com", "password": "NewPassword456!"},
    )
    assert new_login.status_code == 200


async def test_protected_endpoint_missing_invalid_and_expired_headers(
    client: AsyncClient,
    make_user,
):
    user = await make_user(email="hdr@example.com")
    expired = create_access_token(subject=str(user.id), expire_delta=timedelta(seconds=-10))

    assert (await client.get("/api/users/profile")).status_code == 401
    assert (
        await client.get(
            "/api/users/profile",
            headers={"Authorization": "Bearer garbage.token"},
        )
    ).status_code == 401
    assert (
        await client.get(
            "/api/users/profile",
            headers={"Authorization": f"Bearer {expired}"},
        )
    ).status_code == 401
