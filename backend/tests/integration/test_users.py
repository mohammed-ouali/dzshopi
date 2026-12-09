import pytest
from httpx import AsyncClient

BASE_URL = "/api/v1/users"


def _user_payload(
    email: str = "john@example.com",
    password: str = "Password123!",
    first_name: str = "John",
    last_name: str = "Doe",
) -> dict:
    return {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "password": password,
    }


@pytest.mark.asyncio
async def test_create_user_happy_path(client: AsyncClient):
    response = await client.post(
        BASE_URL,
        json=_user_payload(first_name="  John  ", last_name="  Doe  "),
    )
    assert response.status_code == 201
    data = response.json()
    assert data["first_name"] == "John"
    assert data["last_name"] == "Doe"
    assert data["email"] == "john@example.com"
    assert data["is_active"] is True
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_create_user_duplicate_email_returns_409(client: AsyncClient):
    first = await client.post(BASE_URL, json=_user_payload())
    assert first.status_code == 201

    duplicate = await client.post(BASE_URL, json=_user_payload())
    assert duplicate.status_code == 409
    assert duplicate.headers["content-type"] == "application/problem+json"


@pytest.mark.asyncio
async def test_create_user_invalid_email_format_returns_422(client: AsyncClient):
    response = await client.post(
        BASE_URL,
        json=_user_payload(email="invalid-email-format"),
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_users_pagination_search_and_filter(client: AsyncClient):
    await client.post(BASE_URL, json=_user_payload(email="a@example.com", first_name="Alpha"))
    second = await client.post(
        BASE_URL,
        json=_user_payload(email="b@example.com", first_name="Beta"),
    )
    await client.delete(f"{BASE_URL}/{second.json()['id']}")

    active_resp = await client.get(BASE_URL, params={"is_active": True, "q": "Alpha"})
    assert active_resp.status_code == 200
    body = active_resp.json()
    assert body["total"] == 1
    assert body["items"][0]["email"] == "a@example.com"

    inactive_resp = await client.get(BASE_URL, params={"is_active": False})
    assert inactive_resp.status_code == 200
    assert inactive_resp.json()["total"] == 1


@pytest.mark.asyncio
async def test_get_user_by_id_and_404(client: AsyncClient):
    created = await client.post(BASE_URL, json=_user_payload())
    user_id = created.json()["id"]

    resp = await client.get(f"{BASE_URL}/{user_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == user_id

    missing = await client.get(f"{BASE_URL}/999999")
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_update_user_happy_path(client: AsyncClient):
    created = await client.post(BASE_URL, json=_user_payload())
    user_id = created.json()["id"]

    resp = await client.patch(
        f"{BASE_URL}/{user_id}",
        json={"first_name": "Updated", "email": "updated@example.com"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["first_name"] == "Updated"
    assert data["email"] == "updated@example.com"


@pytest.mark.asyncio
async def test_update_user_missing_or_empty_payload_returns_422(client: AsyncClient):
    created = await client.post(BASE_URL, json=_user_payload())
    user_id = created.json()["id"]

    empty_resp = await client.patch(f"{BASE_URL}/{user_id}", json={})
    assert empty_resp.status_code == 422

    null_resp = await client.patch(f"{BASE_URL}/{user_id}", json={"first_name": None})
    assert null_resp.status_code == 422

    missing_body_resp = await client.patch(f"{BASE_URL}/{user_id}")
    assert missing_body_resp.status_code == 422


@pytest.mark.asyncio
async def test_update_user_invalid_email_and_duplicate_email(client: AsyncClient):
    first = await client.post(BASE_URL, json=_user_payload(email="first@example.com"))
    second = await client.post(BASE_URL, json=_user_payload(email="second@example.com"))
    second_id = second.json()["id"]

    invalid_resp = await client.patch(
        f"{BASE_URL}/{second_id}",
        json={"email": "bad-email"},
    )
    assert invalid_resp.status_code == 422

    dup_resp = await client.patch(
        f"{BASE_URL}/{second_id}",
        json={"email": first.json()["email"]},
    )
    assert dup_resp.status_code == 409


@pytest.mark.asyncio
async def test_delete_user_soft_deletes(client: AsyncClient):
    created = await client.post(BASE_URL, json=_user_payload())
    user_id = created.json()["id"]

    deleted = await client.delete(f"{BASE_URL}/{user_id}")
    assert deleted.status_code == 204

    after = await client.get(f"{BASE_URL}/{user_id}")
    assert after.status_code == 404
