from httpx import AsyncClient


async def test_login_rate_limit_returns_429_problem_details_and_retry_after(client: AsyncClient):
    payload = {"email": "missing@example.com", "password": "wrong"}
    for _ in range(5):
        resp = await client.post("/api/auth/login", json=payload)
        assert resp.status_code == 401

    limited = await client.post("/api/auth/login", json=payload)
    assert limited.status_code == 429
    assert limited.headers["content-type"].startswith("application/problem+json")
    assert limited.headers["retry-after"] == "60"
    body = limited.json()
    assert body["status"] == 429
    assert body["title"] == "Too Many Requests"
    assert body["instance"] == "/api/auth/login"


async def test_forgot_password_rate_limit_at_3_requests(client: AsyncClient):
    for _ in range(3):
        resp = await client.post("/api/auth/forgot-password", json={"email": "x@example.com"})
        assert resp.status_code == 202

    limited = await client.post("/api/auth/forgot-password", json={"email": "x@example.com"})
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "60"


async def test_create_order_rate_limit_does_not_limit_admin_get_orders(
    client: AsyncClient,
    make_user,
    make_category,
    make_product,
    make_variant,
    auth_headers,
):
    admin = await make_user(email="admin@example.com", is_admin=True)
    cat = await make_category()
    prod = await make_product(category_id=cat.id)
    variant = await make_variant(product_id=prod.id, stock_quantity=50)

    order_payload = {
        "first_name": "Guest",
        "last_name": "One",
        "customer_phone": "0551234567",
        "wilaya": "Algiers",
        "delivery_desk": "Desk A",
        "items": [{"product_variant_id": variant.id, "quantity": 1}],
    }

    for _ in range(10):
        resp = await client.post("/api/orders", json=order_payload)
        assert resp.status_code == 201

    limited = await client.post("/api/orders", json=order_payload)
    assert limited.status_code == 429
    assert limited.headers["content-type"].startswith("application/problem+json")
    assert limited.headers["retry-after"] == "60"

    # Admin GET /api/orders must NOT be affected by POST /api/orders limiter
    admin_list = await client.get("/api/orders", headers=auth_headers(admin))
    assert admin_list.status_code == 200
    assert admin_list.json()["total"] == 10
