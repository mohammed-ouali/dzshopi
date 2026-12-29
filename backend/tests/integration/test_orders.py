from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


async def test_registered_checkout_deducts_stock_and_clears_cart(
    client: AsyncClient,
    db_session: AsyncSession,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    user = await make_user(email="buyer@example.com")
    headers = auth_headers(user)
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    variant = await make_variant(
        product_id=prod.id,
        sku="CHK-1",
        price=Decimal("1200.00"),
        stock_quantity=10,
    )

    # Empty cart checkout -> 422
    empty = await client.post(
        "/api/orders",
        headers=headers,
        json={"customer_phone": "0551234567", "wilaya": "Algiers", "delivery_desk": "Desk 1"},
    )
    assert empty.status_code == 422

    # Add 3 units to cart and checkout
    await client.post(
        "/api/carts/me/items",
        headers=headers,
        json={"product_variant_id": variant.id, "quantity": 3},
    )
    order_resp = await client.post(
        "/api/orders",
        headers=headers,
        json={"customer_phone": "0551234567", "wilaya": "Algiers", "delivery_desk": "Desk 1"},
    )
    assert order_resp.status_code == 201
    order = order_resp.json()
    assert order["status"] == "PENDING"
    assert Decimal(str(order["subtotal"])) == Decimal("3600.00")
    assert Decimal(str(order["delivery_fee"])) == Decimal("500.00")
    assert Decimal(str(order["total"])) == Decimal("4100.00")

    # Stock deducted: 10 - 3 = 7
    await db_session.refresh(variant)
    assert variant.stock_quantity == 7

    # Cart cleared after checkout
    cart = await client.get("/api/carts/me", headers=headers)
    assert cart.json()["items"] == []


async def test_checkout_insufficient_stock_rolls_back_inventory_and_cart(
    client: AsyncClient,
    db_session: AsyncSession,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    user = await make_user(email="rb@example.com")
    headers = auth_headers(user)
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    v_ok = await make_variant(product_id=prod.id, sku="OK-1", stock_quantity=10)
    v_low = await make_variant(product_id=prod.id, sku="LOW-1", stock_quantity=1)

    await client.post(
        "/api/carts/me/items",
        headers=headers,
        json={"product_variant_id": v_ok.id, "quantity": 2},
    )
    await client.post(
        "/api/carts/me/items",
        headers=headers,
        json={"product_variant_id": v_low.id, "quantity": 5},
    )

    fail = await client.post(
        "/api/orders",
        headers=headers,
        json={"customer_phone": "0551234567", "wilaya": "Oran", "delivery_desk": "Desk 2"},
    )
    assert fail.status_code == 409
    assert fail.headers["content-type"].startswith("application/problem+json")

    # Verify rollback: v_ok stock MUST remain 10 and cart MUST still contain 2 items
    await db_session.refresh(v_ok)
    assert v_ok.stock_quantity == 10
    cart = await client.get("/api/carts/me", headers=headers)
    assert len(cart.json()["items"]) == 2


async def test_guest_checkout_and_cancel_rules(
    client: AsyncClient,
    make_category,
    make_product,
    make_variant,
):
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    variant = await make_variant(product_id=prod.id, sku="GST-1", stock_quantity=5)

    # Missing guest name -> 422
    bad = await client.post(
        "/api/orders",
        json={
            "customer_phone": "0551234567",
            "wilaya": "Algiers",
            "delivery_desk": "Desk 1",
            "items": [{"product_variant_id": variant.id, "quantity": 1}],
        },
    )
    assert bad.status_code == 422

    # Valid guest order -> 201
    ok = await client.post(
        "/api/orders",
        json={
            "first_name": "Guest",
            "last_name": "User",
            "customer_phone": "0551234567",
            "wilaya": "Algiers",
            "delivery_desk": "Desk 1",
            "items": [{"product_variant_id": variant.id, "quantity": 1}],
        },
    )
    assert ok.status_code == 201
    order_id = ok.json()["id"]

    # Guest cannot cancel online -> 403
    cancel = await client.post(f"/api/orders/{order_id}/cancel")
    assert cancel.status_code == 403


async def test_order_ownership_cancellation_restores_stock_and_admin_transitions(
    client: AsyncClient,
    db_session: AsyncSession,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    admin = await make_user(email="admin@example.com", is_admin=True)
    owner = await make_user(email="owner@example.com")
    other = await make_user(email="other@example.com")
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    variant = await make_variant(product_id=prod.id, sku="ORD-1", stock_quantity=10)

    await client.post(
        "/api/carts/me/items",
        headers=auth_headers(owner),
        json={"product_variant_id": variant.id, "quantity": 4},
    )
    created = await client.post(
        "/api/orders",
        headers=auth_headers(owner),
        json={"customer_phone": "0551234567", "wilaya": "Algiers", "delivery_desk": "Desk 1"},
    )
    order_id = created.json()["id"]

    # Other user cannot read or cancel owner's order
    assert (
        await client.get(f"/api/orders/{order_id}", headers=auth_headers(other))
    ).status_code == 404
    assert (
        await client.post(f"/api/orders/{order_id}/cancel", headers=auth_headers(other))
    ).status_code == 404

    # Regular user cannot call admin status transition
    assert (
        await client.post(f"/api/orders/{order_id}/confirm", headers=auth_headers(owner))
    ).status_code == 403

    # Owner cancels pending order -> stock restored from 6 back to 10
    cancelled = await client.post(f"/api/orders/{order_id}/cancel", headers=auth_headers(owner))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    await db_session.refresh(variant)
    assert variant.stock_quantity == 10

    # Admin re-confirms cancelled order -> stock re-deducted to 6
    confirmed = await client.post(f"/api/orders/{order_id}/confirm", headers=auth_headers(admin))
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "CONFIRMED"
    await db_session.refresh(variant)
    assert variant.stock_quantity == 6

    # Owner cannot cancel non-pending order -> 409
    bad_cancel = await client.post(f"/api/orders/{order_id}/cancel", headers=auth_headers(owner))
    assert bad_cancel.status_code == 409

    # Admin progresses order through processing -> shipped -> delivered
    for action, expected in (
        ("process", "PROCESSING"),
        ("ship", "SHIPPED"),
        ("deliver", "DELIVERED"),
    ):
        resp = await client.post(f"/api/orders/{order_id}/{action}", headers=auth_headers(admin))
        assert resp.status_code == 200
        assert resp.json()["status"] == expected
