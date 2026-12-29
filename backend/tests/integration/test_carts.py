from httpx import AsyncClient


async def test_cart_add_increment_update_remove_and_clear(
    client: AsyncClient,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    user = await make_user(email="cart@example.com")
    headers = auth_headers(user)
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    v1 = await make_variant(product_id=prod.id, sku="CART-1", stock_quantity=10)
    v2 = await make_variant(product_id=prod.id, sku="CART-2", stock_quantity=5)

    # Empty cart initially
    empty = await client.get("/api/carts/me", headers=headers)
    assert empty.status_code == 200
    assert empty.json()["items"] == []

    # Add item
    add1 = await client.post(
        "/api/carts/me/items",
        headers=headers,
        json={"product_variant_id": v1.id, "quantity": 2},
    )
    assert add1.status_code == 201
    item1_id = add1.json()["id"]
    assert add1.json()["quantity"] == 2

    # Adding same variant increments quantity
    add1_again = await client.post(
        "/api/carts/me/items",
        headers=headers,
        json={"product_variant_id": v1.id, "quantity": 3},
    )
    assert add1_again.status_code == 201
    assert add1_again.json()["id"] == item1_id
    assert add1_again.json()["quantity"] == 5

    # Update quantity
    upd = await client.patch(
        f"/api/carts/me/items/{item1_id}",
        headers=headers,
        json={"quantity": 4},
    )
    assert upd.status_code == 200
    assert upd.json()["quantity"] == 4

    # Add second item then remove first
    add2 = await client.post(
        "/api/carts/me/items",
        headers=headers,
        json={"product_variant_id": v2.id, "quantity": 1},
    )
    assert add2.status_code == 201

    rem = await client.delete(f"/api/carts/me/items/{item1_id}", headers=headers)
    assert rem.status_code == 204

    after_rem = await client.get("/api/carts/me", headers=headers)
    assert len(after_rem.json()["items"]) == 1
    assert after_rem.json()["items"][0]["product_variant_id"] == v2.id

    # Clear cart
    clr = await client.delete("/api/carts/me/items", headers=headers)
    assert clr.status_code == 204
    assert (await client.get("/api/carts/me", headers=headers)).json()["items"] == []


async def test_cart_ownership_and_invalid_or_inactive_variants(
    client: AsyncClient,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    owner = await make_user(email="owner@example.com")
    other = await make_user(email="other@example.com")
    cat = await make_category()
    active_prod = await make_product(category_id=cat.id, name="Active")
    inactive_prod = await make_product(category_id=cat.id, name="Inactive", is_active=False)
    v_active = await make_variant(product_id=active_prod.id, sku="ACT-1")
    v_inactive = await make_variant(product_id=active_prod.id, sku="INA-1", is_active=False)
    v_in_inactive_prod = await make_variant(product_id=inactive_prod.id, sku="INP-1")

    # Invalid/inactive variants -> 404
    for bad_variant_id in (99999, v_inactive.id, v_in_inactive_prod.id):
        resp = await client.post(
            "/api/carts/me/items",
            headers=auth_headers(owner),
            json={"product_variant_id": bad_variant_id, "quantity": 1},
        )
        assert resp.status_code == 404

    # Owner adds valid item
    added = await client.post(
        "/api/carts/me/items",
        headers=auth_headers(owner),
        json={"product_variant_id": v_active.id, "quantity": 1},
    )
    item_id = added.json()["id"]

    # Another user cannot modify or delete owner's cart item
    assert (
        await client.patch(
            f"/api/carts/me/items/{item_id}",
            headers=auth_headers(other),
            json={"quantity": 9},
        )
    ).status_code == 404
    assert (
        await client.delete(f"/api/carts/me/items/{item_id}", headers=auth_headers(other))
    ).status_code == 404
