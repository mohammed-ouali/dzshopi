from httpx import AsyncClient


async def test_review_create_duplicate_update_deactivate_and_ownership(
    client: AsyncClient,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    admin = await make_user(email="admin@example.com", is_admin=True)
    buyer = await make_user(email="buyer@example.com")
    other = await make_user(email="other@example.com")
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    variant = await make_variant(product_id=prod.id, stock_quantity=10)

    # Cannot review a product the user has never ordered -> 403
    unverified = await client.post(
        "/api/reviews",
        headers=auth_headers(buyer),
        json={"product_id": prod.id, "rating": 5, "comment": "Nice"},
    )
    assert unverified.status_code == 403

    # Buyer adds variant to cart and places order
    await client.post(
        "/api/carts/me/items",
        headers=auth_headers(buyer),
        json={"product_variant_id": variant.id, "quantity": 1},
    )
    order_resp = await client.post(
        "/api/orders",
        headers=auth_headers(buyer),
        json={"customer_phone": "0551234567", "wilaya": "Algiers", "delivery_desk": "Desk A"},
    )
    assert order_resp.status_code == 201

    # Invalid product reference -> 404
    bad_prod = await client.post(
        "/api/reviews",
        headers=auth_headers(buyer),
        json={"product_id": 9999, "rating": 5},
    )
    assert bad_prod.status_code == 404

    # Create review succeeds
    created = await client.post(
        "/api/reviews",
        headers=auth_headers(buyer),
        json={"product_id": prod.id, "rating": 5, "comment": "Great product!"},
    )
    assert created.status_code == 201
    review_id = created.json()["id"]

    # Duplicate review for same user & product -> 409
    dup = await client.post(
        "/api/reviews",
        headers=auth_headers(buyer),
        json={"product_id": prod.id, "rating": 4},
    )
    assert dup.status_code == 409

    # Other user and admin cannot UPDATE buyer's review content -> 403
    assert (
        await client.patch(
            f"/api/reviews/{review_id}",
            headers=auth_headers(other),
            json={"rating": 1},
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/api/reviews/{review_id}",
            headers=auth_headers(admin),
            json={"rating": 1},
        )
    ).status_code == 403

    # Owner updates review
    updated = await client.patch(
        f"/api/reviews/{review_id}",
        headers=auth_headers(buyer),
        json={"rating": 4, "comment": "Still very good"},
    )
    assert updated.status_code == 200
    assert updated.json()["rating"] == 4

    # Other user cannot deactivate -> 403
    assert (
        await client.post(f"/api/reviews/{review_id}/deactivate", headers=auth_headers(other))
    ).status_code == 403

    # Admin can deactivate and reactivate
    assert (
        await client.post(f"/api/reviews/{review_id}/deactivate", headers=auth_headers(admin))
    ).status_code == 204
    assert (await client.get(f"/api/reviews/{review_id}")).status_code == 404
    assert (
        await client.get(f"/api/reviews/{review_id}", headers=auth_headers(admin))
    ).status_code == 200

    assert (
        await client.post(f"/api/reviews/{review_id}/activate", headers=auth_headers(admin))
    ).status_code == 204
    assert (await client.get(f"/api/reviews/{review_id}")).status_code == 200
