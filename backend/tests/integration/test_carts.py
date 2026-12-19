import pytest
from httpx import AsyncClient

from app.modules.carts.schemas import CartItemResponse, CartResponse
from app.modules.products.schemas import ProductVariantResponse
from app.shared.pagination import PaginatedResponse
from tests.helpers import assert_problem_details

BASE_URL = "/api/v1/carts"


async def _create_variant(
    client: AsyncClient,
    product_id: int,
    *,
    sku: str = "SKU-001",
    price: str = "99.99",
    stock_quantity: int = 10,
    is_active: bool = True,
) -> ProductVariantResponse:
    resp = await client.post(
        f"/api/v1/products/{product_id}/variants",
        json={
            "sku": sku,
            "price": price,
            "stock_quantity": stock_quantity,
            "attributes": {"color": "black"},
            "is_active": is_active,
        },
    )
    assert resp.status_code == 201
    return ProductVariantResponse.model_validate(resp.json())


async def _create_cart(client: AsyncClient, user_id: int) -> CartResponse:
    resp = await client.post(BASE_URL, json={"user_id": user_id})
    assert resp.status_code == 201
    return CartResponse.model_validate(resp.json())


# ---------------------------------------------------------------------------
# Cart Happy Paths
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_and_get_cart(client: AsyncClient, create_user):
    user = await create_user(email="cart_user@example.com")

    create_resp = await client.post(BASE_URL, json={"user_id": user.id})
    assert create_resp.status_code == 201
    created = CartResponse.model_validate(create_resp.json())
    assert created.user_id == user.id
    assert created.items == []

    by_id_resp = await client.get(f"{BASE_URL}/{created.id}")
    assert by_id_resp.status_code == 200
    assert CartResponse.model_validate(by_id_resp.json()).id == created.id

    by_user_resp = await client.get(f"{BASE_URL}/user/{user.id}")
    assert by_user_resp.status_code == 200
    fetched = CartResponse.model_validate(by_user_resp.json())
    assert fetched.id == created.id
    assert fetched.user_id == user.id


@pytest.mark.asyncio
async def test_list_carts_pagination(client: AsyncClient, create_user):
    for i in range(3):
        user = await create_user(email=f"list_cart_{i}@example.com")
        await _create_cart(client, user.id)

    page1_resp = await client.get(BASE_URL, params={"page": 1, "limit": 2})
    assert page1_resp.status_code == 200
    page1 = PaginatedResponse[CartResponse].model_validate(page1_resp.json())
    assert page1.total == 3
    assert page1.page == 1
    assert page1.limit == 2
    assert len(page1.items) == 2

    page2_resp = await client.get(BASE_URL, params={"page": 2, "limit": 2})
    assert page2_resp.status_code == 200
    page2 = PaginatedResponse[CartResponse].model_validate(page2_resp.json())
    assert page2.total == 3
    assert len(page2.items) == 1

    beyond_resp = await client.get(BASE_URL, params={"page": 5, "limit": 2})
    assert beyond_resp.status_code == 200
    beyond = PaginatedResponse[CartResponse].model_validate(beyond_resp.json())
    assert beyond.total == 3
    assert beyond.items == []


@pytest.mark.asyncio
async def test_update_and_delete_cart(client: AsyncClient, create_user):
    user1 = await create_user(email="u1_cart@example.com")
    user2 = await create_user(email="u2_cart@example.com")
    cart = await _create_cart(client, user1.id)

    patch_resp = await client.patch(
        f"{BASE_URL}/{cart.id}",
        json={"user_id": user2.id},
    )
    assert patch_resp.status_code == 200
    updated = CartResponse.model_validate(patch_resp.json())
    assert updated.user_id == user2.id

    del_resp = await client.delete(f"{BASE_URL}/{cart.id}")
    assert del_resp.status_code == 204

    get_deleted = await client.get(f"{BASE_URL}/{cart.id}")
    assert_problem_details(
        get_deleted,
        status_code=404,
        title="Cart Not Found",
        instance=f"{BASE_URL}/{cart.id}",
        has_invalid_params=False,
    )


# ---------------------------------------------------------------------------
# Cart Error Paths & Edge Cases
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cart_duplicate_user_returns_409(client: AsyncClient, create_user):
    user1 = await create_user(email="dup1@example.com")
    user2 = await create_user(email="dup2@example.com")
    await _create_cart(client, user1.id)
    cart2 = await _create_cart(client, user2.id)

    dup_create = await client.post(BASE_URL, json={"user_id": user1.id})
    assert_problem_details(
        dup_create,
        status_code=409,
        title="Cart Conflict",
        instance=BASE_URL,
        has_invalid_params=False,
    )

    dup_update = await client.patch(
        f"{BASE_URL}/{cart2.id}",
        json={"user_id": user1.id},
    )
    assert_problem_details(
        dup_update,
        status_code=409,
        title="Cart Conflict",
        instance=f"{BASE_URL}/{cart2.id}",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_cart_not_found_returns_404(client: AsyncClient):
    for method, url, kwargs in [
        ("GET", f"{BASE_URL}/999999", {}),
        ("GET", f"{BASE_URL}/user/999999", {}),
        ("PATCH", f"{BASE_URL}/999999", {"json": {"user_id": 1}}),
        ("DELETE", f"{BASE_URL}/999999", {}),
        ("GET", f"{BASE_URL}/999999/items", {}),
        ("POST", f"{BASE_URL}/999999/items", {"json": {"product_variant_id": 1, "quantity": 1}}),
        ("DELETE", f"{BASE_URL}/999999/items", {}),
    ]:
        resp = await client.request(method, url, **kwargs)
        assert_problem_details(
            resp,
            status_code=404,
            title="Cart Not Found",
            instance=url,
            has_invalid_params=False,
        )


@pytest.mark.asyncio
async def test_cart_validation_errors_return_422(client: AsyncClient, create_user):
    user = await create_user(email="val_cart@example.com")
    cart = await _create_cart(client, user.id)

    bad_create = await client.post(BASE_URL, json={"user_id": 0})
    assert_problem_details(
        bad_create,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )

    empty_patch = await client.patch(f"{BASE_URL}/{cart.id}", json={})
    assert_problem_details(
        empty_patch,
        status_code=422,
        title="Validation Error",
        instance=f"{BASE_URL}/{cart.id}",
        has_invalid_params=True,
    )

    null_patch = await client.patch(f"{BASE_URL}/{cart.id}", json={"user_id": None})
    assert_problem_details(
        null_patch,
        status_code=422,
        title="Validation Error",
        instance=f"{BASE_URL}/{cart.id}",
        has_invalid_params=True,
    )

    bad_page = await client.get(BASE_URL, params={"page": 0, "limit": 101})
    assert_problem_details(
        bad_page,
        status_code=422,
        title="Validation Error",
        instance=BASE_URL,
        has_invalid_params=True,
    )


# ---------------------------------------------------------------------------
# Cart Item Happy Paths
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cart_item_crud_and_clear(
    client: AsyncClient,
    create_user,
    create_category,
    create_product,
):
    user = await create_user(email="items_user@example.com")
    category = await create_category(name="Electronics")
    product = await create_product(category_id=category.id, name="Phone")
    v1 = await _create_variant(client, product.id, sku="SKU-1", stock_quantity=5)
    v2 = await _create_variant(client, product.id, sku="SKU-2", stock_quantity=5)
    v3 = await _create_variant(client, product.id, sku="SKU-3", stock_quantity=5)
    cart = await _create_cart(client, user.id)

    # Create with default quantity=1
    add1 = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": v1.id},
    )
    assert add1.status_code == 201
    item1 = CartItemResponse.model_validate(add1.json())
    assert item1.cart_id == cart.id
    assert item1.product_variant_id == v1.id
    assert item1.quantity == 1

    # Create with explicit quantity=3
    add2 = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": v2.id, "quantity": 3},
    )
    assert add2.status_code == 201
    item2 = CartItemResponse.model_validate(add2.json())

    # Cart response includes items
    cart_resp = await client.get(f"{BASE_URL}/{cart.id}")
    assert cart_resp.status_code == 200
    assert len(CartResponse.model_validate(cart_resp.json()).items) == 2

    # Paginated list of cart items
    list_resp = await client.get(
        f"{BASE_URL}/{cart.id}/items",
        params={"page": 1, "limit": 1},
    )
    assert list_resp.status_code == 200
    page1 = PaginatedResponse[CartItemResponse].model_validate(list_resp.json())
    assert page1.total == 2
    assert len(page1.items) == 1

    # Get single item
    get_resp = await client.get(f"{BASE_URL}/{cart.id}/items/{item1.id}")
    assert get_resp.status_code == 200
    assert CartItemResponse.model_validate(get_resp.json()).id == item1.id

    # Update quantity & variant (including exact stock boundary)
    upd_resp = await client.patch(
        f"{BASE_URL}/{cart.id}/items/{item1.id}",
        json={"product_variant_id": v3.id, "quantity": 5},
    )
    assert upd_resp.status_code == 200
    updated = CartItemResponse.model_validate(upd_resp.json())
    assert updated.product_variant_id == v3.id
    assert updated.quantity == 5

    # Delete single item
    del_resp = await client.delete(f"{BASE_URL}/{cart.id}/items/{item2.id}")
    assert del_resp.status_code == 204

    # Clear remaining items
    clear_resp = await client.delete(f"{BASE_URL}/{cart.id}/items")
    assert clear_resp.status_code == 204

    after_clear = await client.get(f"{BASE_URL}/{cart.id}/items")
    assert after_clear.status_code == 200
    assert PaginatedResponse[CartItemResponse].model_validate(after_clear.json()).total == 0

    # Clearing an already-empty cart is idempotent
    clear_again = await client.delete(f"{BASE_URL}/{cart.id}/items")
    assert clear_again.status_code == 204


# ---------------------------------------------------------------------------
# Cart Item Error Paths & Edge Cases
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cart_item_duplicate_variant_returns_409(
    client: AsyncClient,
    create_user,
    create_category,
    create_product,
):
    user = await create_user(email="dup_item@example.com")
    category = await create_category(name="Gadgets")
    product = await create_product(category_id=category.id)
    v1 = await _create_variant(client, product.id, sku="DUP-1", stock_quantity=10)
    v2 = await _create_variant(client, product.id, sku="DUP-2", stock_quantity=10)
    cart = await _create_cart(client, user.id)

    r1 = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": v1.id, "quantity": 1},
    )
    assert r1.status_code == 201
    r2 = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": v2.id, "quantity": 1},
    )
    assert r2.status_code == 201
    item2 = CartItemResponse.model_validate(r2.json())

    # Duplicate on create
    dup_create = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": v1.id, "quantity": 2},
    )
    assert_problem_details(
        dup_create,
        status_code=409,
        title="Cart Item Conflict",
        instance=f"{BASE_URL}/{cart.id}/items",
        has_invalid_params=False,
    )

    # Duplicate on update
    dup_update = await client.patch(
        f"{BASE_URL}/{cart.id}/items/{item2.id}",
        json={"product_variant_id": v1.id},
    )
    assert_problem_details(
        dup_update,
        status_code=409,
        title="Cart Item Conflict",
        instance=f"{BASE_URL}/{cart.id}/items/{item2.id}",
        has_invalid_params=False,
    )

    # Updating to same variant_id should succeed (no self-conflict)
    same_variant = await client.patch(
        f"{BASE_URL}/{cart.id}/items/{item2.id}",
        json={"product_variant_id": v2.id, "quantity": 2},
    )
    assert same_variant.status_code == 200


@pytest.mark.asyncio
async def test_cart_item_insufficient_stock_and_inactive_variant(
    client: AsyncClient,
    create_user,
    create_category,
    create_product,
):
    user = await create_user(email="stock_user@example.com")
    category = await create_category(name="StockCat")
    product = await create_product(category_id=category.id)
    limited = await _create_variant(client, product.id, sku="LIM-1", stock_quantity=3)
    inactive = await _create_variant(
        client,
        product.id,
        sku="INACT-1",
        stock_quantity=10,
        is_active=False,
    )
    cart = await _create_cart(client, user.id)

    # Inactive variant -> 404
    inactive_resp = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": inactive.id, "quantity": 1},
    )
    assert_problem_details(
        inactive_resp,
        status_code=404,
        title="Product Variant Not Found",
        instance=f"{BASE_URL}/{cart.id}/items",
        has_invalid_params=False,
    )

    # Missing variant -> 404
    missing_resp = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": 999999, "quantity": 1},
    )
    assert_problem_details(
        missing_resp,
        status_code=404,
        title="Product Variant Not Found",
        instance=f"{BASE_URL}/{cart.id}/items",
        has_invalid_params=False,
    )

    # Exceeds stock on create -> 400
    over_create = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": limited.id, "quantity": 4},
    )
    assert_problem_details(
        over_create,
        status_code=400,
        title="Insufficient Stock",
        instance=f"{BASE_URL}/{cart.id}/items",
        has_invalid_params=False,
    )

    # Exact stock boundary succeeds
    ok_create = await client.post(
        f"{BASE_URL}/{cart.id}/items",
        json={"product_variant_id": limited.id, "quantity": 3},
    )
    assert ok_create.status_code == 201
    item = CartItemResponse.model_validate(ok_create.json())

    # Exceeds stock on update -> 400
    over_update = await client.patch(
        f"{BASE_URL}/{cart.id}/items/{item.id}",
        json={"quantity": 4},
    )
    assert_problem_details(
        over_update,
        status_code=400,
        title="Insufficient Stock",
        instance=f"{BASE_URL}/{cart.id}/items/{item.id}",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_cart_item_cross_cart_isolation_and_validation(
    client: AsyncClient,
    create_user,
    create_category,
    create_product,
):
    u1 = await create_user(email="iso1@example.com")
    u2 = await create_user(email="iso2@example.com")
    category = await create_category(name="IsoCat")
    product = await create_product(category_id=category.id)
    variant = await _create_variant(client, product.id, sku="ISO-1", stock_quantity=5)

    cart1 = await _create_cart(client, u1.id)
    cart2 = await _create_cart(client, u2.id)

    item_resp = await client.post(
        f"{BASE_URL}/{cart1.id}/items",
        json={"product_variant_id": variant.id, "quantity": 1},
    )
    assert item_resp.status_code == 201
    item = CartItemResponse.model_validate(item_resp.json())

    # Accessing cart1's item via cart2 returns 404
    for method, kwargs in [
        ("GET", {}),
        ("PATCH", {"json": {"quantity": 2}}),
        ("DELETE", {}),
    ]:
        url = f"{BASE_URL}/{cart2.id}/items/{item.id}"
        resp = await client.request(method, url, **kwargs)
        assert_problem_details(
            resp,
            status_code=404,
            title="Cart Item Not Found",
            instance=url,
            has_invalid_params=False,
        )

    # Validation errors on cart item create/update
    bad_qty = await client.post(
        f"{BASE_URL}/{cart1.id}/items",
        json={"product_variant_id": variant.id, "quantity": 0},
    )
    assert_problem_details(
        bad_qty,
        status_code=422,
        title="Validation Error",
        instance=f"{BASE_URL}/{cart1.id}/items",
        has_invalid_params=True,
    )

    empty_upd = await client.patch(f"{BASE_URL}/{cart1.id}/items/{item.id}", json={})
    assert_problem_details(
        empty_upd,
        status_code=422,
        title="Validation Error",
        instance=f"{BASE_URL}/{cart1.id}/items/{item.id}",
        has_invalid_params=True,
    )
