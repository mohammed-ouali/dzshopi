import pytest
from httpx import AsyncClient

from app.modules.categories.schemas import CategoryResponse
from tests.helpers import assert_problem_details

BASE_URL = "/api/v1/categories"


@pytest.mark.asyncio
async def test_create_category(client: AsyncClient):
    response = await client.post(
        BASE_URL,
        json={"name": "  Electronics  ", "description": "  Phones and laptops  "},
    )
    assert response.status_code == 201
    category = CategoryResponse.model_validate(response.json())
    assert category.name == "Electronics"
    assert category.description == "Phones and laptops"
    assert category.is_active is True

    blank_desc = await client.post(
        BASE_URL,
        json={"name": "Accessories", "description": "   "},
    )
    assert blank_desc.status_code == 201
    assert CategoryResponse.model_validate(blank_desc.json()).description is None


@pytest.mark.asyncio
async def test_create_category_duplicate_name_returns_409(client: AsyncClient, create_category):
    await create_category(name="Clothing")

    duplicate = await client.post(BASE_URL, json={"name": "Clothing"})
    assert_problem_details(
        duplicate,
        status_code=409,
        title="Category Name Conflict",
        instance=BASE_URL,
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_create_category_invalid_payload_returns_422(client: AsyncClient):
    response = await client.post(BASE_URL, json={"name": "   "})
    assert_problem_details(
        response,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_list_categories_and_filter_by_is_active(client: AsyncClient, create_category):
    await create_category(name="Active Cat", is_active=True)
    await create_category(name="Inactive Cat", is_active=False)

    all_resp = await client.get(BASE_URL)
    assert all_resp.status_code == 200
    all_items = [CategoryResponse.model_validate(item) for item in all_resp.json()]
    assert len(all_items) == 2

    active_resp = await client.get(BASE_URL, params={"is_active": True})
    assert active_resp.status_code == 200
    active_items = [CategoryResponse.model_validate(item) for item in active_resp.json()]
    assert len(active_items) == 1
    assert active_items[0].name == "Active Cat"

    inactive_resp = await client.get(BASE_URL, params={"is_active": False})
    assert inactive_resp.status_code == 200
    inactive_items = [CategoryResponse.model_validate(item) for item in inactive_resp.json()]
    assert len(inactive_items) == 1
    assert inactive_items[0].name == "Inactive Cat"

    bad_query = await client.get(BASE_URL, params={"is_active": "not-a-bool"})
    assert_problem_details(
        bad_query,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_get_category_by_id_and_404(client: AsyncClient, create_category):
    created = await create_category(name="Books", description="Fiction and non-fiction")

    response = await client.get(f"{BASE_URL}/{created.id}")
    assert response.status_code == 200
    fetched = CategoryResponse.model_validate(response.json())
    assert fetched.id == created.id
    assert fetched.name == "Books"
    assert fetched.description == "Fiction and non-fiction"

    missing = await client.get(f"{BASE_URL}/999999")
    assert_problem_details(
        missing,
        status_code=404,
        title="Category Not Found",
        instance=f"{BASE_URL}/999999",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_update_category(client: AsyncClient, create_category):
    created = await create_category(name="Home", description="Old description")

    response = await client.patch(
        f"{BASE_URL}/{created.id}",
        json={"name": "  Home & Kitchen  ", "description": "New description"},
    )
    assert response.status_code == 200
    updated = CategoryResponse.model_validate(response.json())
    assert updated.name == "Home & Kitchen"
    assert updated.description == "New description"

    clear_desc = await client.patch(
        f"{BASE_URL}/{created.id}",
        json={"description": None},
    )
    assert clear_desc.status_code == 200
    assert CategoryResponse.model_validate(clear_desc.json()).description is None


@pytest.mark.asyncio
async def test_update_category_errors(client: AsyncClient, create_category):
    await create_category(name="Sports")
    second = await create_category(name="Outdoors")
    url = f"{BASE_URL}/{second.id}"

    dup_resp = await client.patch(url, json={"name": "Sports"})
    assert_problem_details(
        dup_resp,
        status_code=409,
        title="Category Name Conflict",
        instance=url,
        has_invalid_params=False,
    )

    for payload in ({}, {"name": None}, {"name": "   "}, {"is_active": None}):
        bad_resp = await client.patch(url, json=payload)
        assert_problem_details(
            bad_resp,
            status_code=422,
            title="Validation Error",
            instance=url,
            has_invalid_params=True,
        )

    missing_resp = await client.patch(f"{BASE_URL}/999999", json={"name": "Ghost"})
    assert_problem_details(
        missing_resp,
        status_code=404,
        title="Category Not Found",
        instance=f"{BASE_URL}/999999",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_delete_category_soft_deletes_and_404(client: AsyncClient, create_category):
    created = await create_category(name="Beauty")

    delete_resp = await client.delete(f"{BASE_URL}/{created.id}")
    assert delete_resp.status_code == 204

    active_resp = await client.get(BASE_URL, params={"is_active": True})
    assert active_resp.status_code == 200
    assert all(item["id"] != created.id for item in active_resp.json())

    inactive_resp = await client.get(BASE_URL, params={"is_active": False})
    assert inactive_resp.status_code == 200
    assert any(item["id"] == created.id for item in inactive_resp.json())

    missing = await client.delete(f"{BASE_URL}/999999")
    assert_problem_details(
        missing,
        status_code=404,
        title="Category Not Found",
        instance=f"{BASE_URL}/999999",
        has_invalid_params=False,
    )
