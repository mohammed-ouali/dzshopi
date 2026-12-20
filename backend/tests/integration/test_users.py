import pytest
from httpx import AsyncClient

from app.modules.users.schemas import UserResponse
from app.shared.pagination import PaginatedResponse
from tests.helpers import assert_problem_details, user_payload

BASE_URL = "/api/v1/users"


@pytest.mark.asyncio
async def test_create_user_happy_path(client: AsyncClient):
    response = await client.post(
        BASE_URL,
        json=user_payload(first_name="  John  ", last_name="  Doe  "),
    )
    assert response.status_code == 201
    data = response.json()
    assert "password_hash" not in data
    user = UserResponse.model_validate(data)
    assert user.first_name == "John"
    assert user.last_name == "Doe"
    assert user.email == "john@example.com"
    assert user.is_active is True


@pytest.mark.asyncio
async def test_create_user_duplicate_email_returns_409(client: AsyncClient, create_user):
    await create_user(email="john@example.com")

    duplicate = await client.post(BASE_URL, json=user_payload(email="john@example.com"))
    assert_problem_details(
        duplicate,
        status_code=409,
        title="Email Already Exists",
        instance=BASE_URL,
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_create_user_invalid_payload_returns_422(client: AsyncClient):
    bad_email = await client.post(
        BASE_URL,
        json=user_payload(email="invalid-email-format"),
    )
    assert_problem_details(
        bad_email,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )

    blank_name = await client.post(
        BASE_URL,
        json=user_payload(first_name="   "),
    )
    assert_problem_details(
        blank_name,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_list_users_pagination_search_sort_and_filter(client: AsyncClient, create_user):
    await create_user(email="a@example.com", first_name="Alpha")
    second = await create_user(email="b@example.com", first_name="Beta")
    await create_user(email="c@example.com", first_name="Charlie")
    await client.delete(f"{BASE_URL}/{second.id}")

    active_resp = await client.get(BASE_URL, params={"is_active": True, "q": "Alpha"})
    assert active_resp.status_code == 200
    active_page = PaginatedResponse[UserResponse].model_validate(active_resp.json())
    assert active_page.total == 1
    assert active_page.items[0].email == "a@example.com"

    sorted_resp = await client.get(
        BASE_URL,
        params={"is_active": True, "sort_by": "first_name", "order": "desc", "page": 1, "limit": 1},
    )
    assert sorted_resp.status_code == 200
    sorted_page = PaginatedResponse[UserResponse].model_validate(sorted_resp.json())
    assert sorted_page.total == 2
    assert len(sorted_page.items) == 1
    assert sorted_page.items[0].first_name == "Charlie"

    inactive_resp = await client.get(BASE_URL, params={"is_active": False})
    assert inactive_resp.status_code == 200
    inactive_page = PaginatedResponse[UserResponse].model_validate(inactive_resp.json())
    assert inactive_page.total == 1
    assert inactive_page.items[0].id == second.id


@pytest.mark.asyncio
async def test_list_users_invalid_pagination_returns_422(client: AsyncClient):
    resp = await client.get(BASE_URL, params={"page": 0, "limit": 101})
    assert_problem_details(
        resp,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_get_user_by_id_and_404(client: AsyncClient, create_user):
    created = await create_user()

    resp = await client.get(f"{BASE_URL}/{created.id}")
    assert resp.status_code == 200
    fetched = UserResponse.model_validate(resp.json())
    assert fetched.id == created.id

    missing = await client.get(f"{BASE_URL}/999999")
    assert_problem_details(
        missing,
        status_code=404,
        title="User Not Found",
        instance=f"{BASE_URL}/999999",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_update_user_happy_path(client: AsyncClient, create_user):
    created = await create_user()

    resp = await client.patch(
        f"{BASE_URL}/{created.id}",
        json={"first_name": "  Updated  ", "email": "updated@example.com"},
    )
    assert resp.status_code == 200
    updated = UserResponse.model_validate(resp.json())
    assert updated.first_name == "Updated"
    assert updated.email == "updated@example.com"


@pytest.mark.asyncio
async def test_update_user_invalid_payloads_return_422(client: AsyncClient, create_user):
    created = await create_user()
    url = f"{BASE_URL}/{created.id}"

    for kwargs in (
        {"json": {}},
        {"json": {"first_name": None}},
        {"json": {"first_name": "   "}},
        {"json": {"email": "bad-email"}},
        {},
    ):
        resp = await client.patch(url, **kwargs)
        assert_problem_details(
            resp,
            status_code=422,
            title="Validation Error",
            instance=url,
            has_invalid_params=True,
        )


@pytest.mark.asyncio
async def test_update_user_not_found_and_duplicate_email(client: AsyncClient, create_user):
    first = await create_user(email="first@example.com")
    second = await create_user(email="second@example.com")

    dup_resp = await client.patch(
        f"{BASE_URL}/{second.id}",
        json={"email": first.email},
    )
    assert_problem_details(
        dup_resp,
        status_code=409,
        title="Email Already Exists",
        instance=f"{BASE_URL}/{second.id}",
        has_invalid_params=False,
    )

    missing_resp = await client.patch(
        f"{BASE_URL}/999999",
        json={"first_name": "Ghost"},
    )
    assert_problem_details(
        missing_resp,
        status_code=404,
        title="User Not Found",
        instance=f"{BASE_URL}/999999",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_delete_user_soft_deletes_and_404(client: AsyncClient, create_user):
    created = await create_user()

    deleted = await client.delete(f"{BASE_URL}/{created.id}")
    assert deleted.status_code == 204

    after = await client.get(f"{BASE_URL}/{created.id}")
    assert_problem_details(
        after,
        status_code=404,
        title="User Not Found",
        instance=f"{BASE_URL}/{created.id}",
        has_invalid_params=False,
    )

    missing_del = await client.delete(f"{BASE_URL}/999999")
    assert_problem_details(
        missing_del,
        status_code=404,
        title="User Not Found",
        instance=f"{BASE_URL}/999999",
        has_invalid_params=False,
    )
