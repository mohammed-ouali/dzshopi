from decimal import Decimal
from unittest.mock import AsyncMock

from httpx import AsyncClient

from app.core.cache import CacheService
from app.modules.products.service import ProductService


async def test_product_crud_filtering_pagination_sorting_and_visibility(
    client: AsyncClient,
    make_user,
    make_category,
    auth_headers,
):
    admin = await make_user(email="admin@example.com", is_admin=True)
    regular = await make_user(email="reg@example.com")
    cat1 = await make_category(name="Phones")
    cat2 = await make_category(name="Laptops")
    headers = auth_headers(admin)

    # Non-admin forbidden from admin product endpoints
    assert (await client.get("/api/products", headers=auth_headers(regular))).status_code == 403
    assert (
        await client.post(
            "/api/products",
            headers=auth_headers(regular),
            json={"name": "No", "category_id": cat1.id},
        )
    ).status_code == 403

    # Create products
    p1 = (
        await client.post(
            "/api/products",
            headers=headers,
            json={"name": "Alpha Phone", "category_id": cat1.id, "description": "Flagship"},
        )
    ).json()
    p2 = (
        await client.post(
            "/api/products",
            headers=headers,
            json={"name": "Beta Laptop", "category_id": cat2.id, "description": "Ultrabook"},
        )
    ).json()
    p3 = (
        await client.post(
            "/api/products",
            headers=headers,
            json={"name": "Gamma Phone", "category_id": cat1.id, "description": "Budget"},
        )
    ).json()

    # Add variants
    v1 = await client.post(
        f"/api/products/{p1['id']}/variants",
        headers=headers,
        json={"sku": "ALPHA-BLK", "price": "500.00", "stock_quantity": 5, "attributes": {"c": "b"}},
    )
    assert v1.status_code == 201

    # Duplicate SKU -> 409
    dup_sku = await client.post(
        f"/api/products/{p1['id']}/variants",
        headers=headers,
        json={"sku": "ALPHA-BLK", "price": "500.00", "stock_quantity": 5},
    )
    assert dup_sku.status_code == 409

    # Filtering, pagination, sorting on public cards
    filtered = await client.get(f"/api/products/cards?category_id={cat1.id}")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 2

    searched = await client.get("/api/products/cards?q=ultrabook")
    assert searched.status_code == 200
    assert searched.json()["total"] == 1
    assert searched.json()["items"][0]["id"] == p2["id"]

    paged = await client.get("/api/products/cards?page=1&limit=1&sort_by=name&order=desc")
    assert paged.status_code == 200
    assert paged.json()["total"] == 3
    assert paged.json()["items"][0]["id"] == p3["id"]

    # Deactivate hides product from public cards
    deact = await client.post(f"/api/products/{p1['id']}/deactivate", headers=headers)
    assert deact.status_code == 204
    assert (await client.get(f"/api/products/cards/{p1['id']}")).status_code == 404

    # Cannot activate variant while parent product is inactive
    act_v = await client.post(
        f"/api/products/{p1['id']}/variants/{v1.json()['id']}/activate",
        headers=headers,
    )
    assert act_v.status_code == 409

    # Reactivate product
    act_p = await client.post(f"/api/products/{p1['id']}/activate", headers=headers)
    assert act_p.status_code == 204
    assert (await client.get(f"/api/products/cards/{p1['id']}")).status_code == 200


async def test_product_cards_caching_keys_and_invalidation(
    client: AsyncClient,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
    fake_redis,
):
    admin = await make_user(email="admin@example.com", is_admin=True)
    headers = auth_headers(admin)
    cat = await make_category(name="Gadgets")
    prod = await make_product(category_id=cat.id, name="Watch")
    variant = await make_variant(product_id=prod.id, sku="W-1", price=Decimal("150.00"))

    # Cache MISS -> populates Redis
    r1 = await client.get(f"/api/products/cards/{prod.id}")
    assert r1.status_code == 200
    assert r1.json()["name"] == "Watch"
    assert await fake_redis.get(f"product_cards:{prod.id}") is not None

    # List endpoint creates separate keys per query parameters
    await client.get("/api/products/cards?page=1&limit=10")
    await client.get("/api/products/cards?page=1&limit=5&sort_by=name&order=desc")
    list_keys = [k async for k in fake_redis.scan_iter(match="product_cards:list:*")]
    assert len(list_keys) == 2

    # Updating product invalidates all product_cards:* keys
    upd = await client.patch(
        f"/api/products/{prod.id}",
        headers=headers,
        json={"name": "Smart Watch"},
    )
    assert upd.status_code == 200
    remaining_keys = [k async for k in fake_redis.scan_iter(match="product_cards:*")]
    assert remaining_keys == []

    # Re-warm card cache and verify updated data is returned
    r2 = await client.get(f"/api/products/cards/{prod.id}")
    assert r2.json()["name"] == "Smart Watch"
    assert await fake_redis.get(f"product_cards:{prod.id}") is not None

    # Updating variant also invalidates cache
    v_upd = await client.patch(
        f"/api/products/{prod.id}/variants/{variant.id}",
        headers=headers,
        json={"price": "199.99"},
    )
    assert v_upd.status_code == 200
    assert [k async for k in fake_redis.scan_iter(match="product_cards:*")] == []

    # Re-fetch reflects new Decimal price accurately through cache round-trip
    r3 = await client.get(f"/api/products/cards/{prod.id}")
    assert Decimal(str(r3.json()["variant_prices"][0])) == Decimal("199.99")
    r4 = await client.get(f"/api/products/cards/{prod.id}")
    assert Decimal(str(r4.json()["variant_prices"][0])) == Decimal("199.99")


async def test_product_card_cache_falls_back_when_redis_unavailable(
    db_session,
    make_category,
    make_product,
):
    cat = await make_category(name="Audio")
    prod = await make_product(category_id=cat.id, name="Speaker")

    broken_redis = AsyncMock()
    broken_redis.get.side_effect = ConnectionError("Redis down")
    broken_redis.set.side_effect = ConnectionError("Redis down")

    service = ProductService(session=db_session, cache=CacheService(broken_redis))
    card = await service.get_product_card(prod.id)
    assert card.id == prod.id
    assert card.name == "Speaker"
