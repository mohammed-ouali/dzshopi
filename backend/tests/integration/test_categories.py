from unittest.mock import AsyncMock

from httpx import AsyncClient

from app.core.cache import CacheService
from app.modules.categories.service import CategoryService


async def test_category_crud_and_activation_lifecycle(
    client: AsyncClient,
    make_user,
    auth_headers,
    fake_redis,
):
    admin = await make_user(email="admin@example.com", is_admin=True)
    headers = auth_headers(admin)

    # Create
    created = await client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Shoes", "description": "All shoes", "is_active": True},
    )
    assert created.status_code == 201
    cat_id = created.json()["id"]
    assert created.json()["name"] == "Shoes"

    # Duplicate name -> 409
    dup = await client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Shoes"},
    )
    assert dup.status_code == 409

    # Update
    updated = await client.patch(
        f"/api/categories/{cat_id}",
        headers=headers,
        json={"description": "Running shoes"},
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "Running shoes"

    # Public can retrieve active category (populates cache)
    pub_get = await client.get(f"/api/categories/{cat_id}")
    assert pub_get.status_code == 200
    assert await fake_redis.get(f"categories:{cat_id}") is not None

    # Deactivate invalidates cache and hides from public
    deact = await client.post(f"/api/categories/{cat_id}/deactivate", headers=headers)
    assert deact.status_code == 204
    assert await fake_redis.get(f"categories:{cat_id}") is None

    # Public cannot see inactive category via list or get-by-id
    pub_list = await client.get("/api/categories")
    assert pub_list.status_code == 200
    assert pub_list.json() == []

    pub_inactive = await client.get(f"/api/categories/{cat_id}")
    assert pub_inactive.status_code == 404

    # Admin CAN see inactive category (and caching it must NOT leak to public!)
    adm_inactive = await client.get(f"/api/categories/{cat_id}", headers=headers)
    assert adm_inactive.status_code == 200
    assert adm_inactive.json()["is_active"] is False

    pub_after_admin_cache = await client.get(f"/api/categories/{cat_id}")
    assert pub_after_admin_cache.status_code == 404

    # Regular user also cannot see inactive category
    regular = await make_user(email="reg@example.com")
    reg_inactive = await client.get(f"/api/categories/{cat_id}", headers=auth_headers(regular))
    assert reg_inactive.status_code == 404

    # Admin reactivates category
    act = await client.post(f"/api/categories/{cat_id}/activate", headers=headers)
    assert act.status_code == 204
    assert (await client.get(f"/api/categories/{cat_id}")).status_code == 200


async def test_category_non_admin_cannot_mutate(client: AsyncClient, make_user, auth_headers):
    user = await make_user(email="u@example.com")
    assert (
        await client.post("/api/categories", headers=auth_headers(user), json={"name": "X"})
    ).status_code == 403


async def test_category_service_falls_back_when_redis_unavailable(db_session, make_category):
    cat = await make_category(name="Books")
    broken_redis = AsyncMock()
    broken_redis.get.side_effect = ConnectionError("Redis down")
    broken_redis.set.side_effect = ConnectionError("Redis down")

    service = CategoryService(session=db_session, cache=CacheService(broken_redis))
    result = await service.get_by_id(cat.id, is_admin=False)
    assert result.id == cat.id
    assert result.name == "Books"
