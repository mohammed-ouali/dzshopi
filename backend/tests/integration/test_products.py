from decimal import Decimal

import pytest
from httpx import AsyncClient

from app.core.exceptions import StorageErrorException
from app.modules.products.schemas import (
    ProductCardResponse,
    ProductImageResponse,
    ProductResponse,
    ProductVariantResponse,
)
from app.shared.pagination import PaginatedResponse
from tests.helpers import assert_problem_details

PRODUCTS_URL = "/api/products"


async def _upload_image(
    client: AsyncClient,
    product_id: int,
    *,
    filename: str = "photo.jpg",
    content: bytes = b"fake-image-bytes",
    alt_text: str | None = None,
    position: int = 0,
):
    data: dict[str, str] = {"position": str(position)}
    if alt_text is not None:
        data["alt_text"] = alt_text
    return await client.post(
        f"{PRODUCTS_URL}/{product_id}/images",
        files={"file": (filename, content, "image/jpeg")},
        data=data,
    )


# Products


@pytest.mark.asyncio
async def test_create_product(client: AsyncClient, create_category):
    category = await create_category()
    resp = await client.post(
        PRODUCTS_URL,
        json={
            "name": "  Phone 1  ",
            "category_id": category.id,
            "description": "  A sleek smartphone.  ",
        },
    )
    assert resp.status_code == 201
    product = ProductResponse.model_validate(resp.json())
    assert product.name == "Phone 1"
    assert product.category_id == category.id
    assert product.description == "A sleek smartphone."
    assert product.is_active is True


@pytest.mark.asyncio
async def test_create_product_errors(client: AsyncClient, create_category):
    missing_cat = await client.post(
        PRODUCTS_URL,
        json={"name": "Orphan Product", "category_id": 999999},
    )
    assert_problem_details(
        missing_cat,
        status_code=404,
        title="Category Not Found",
        instance=PRODUCTS_URL,
        has_invalid_params=False,
    )

    category = await create_category()
    for payload in (
        {"name": "   ", "category_id": category.id},
        {"name": "Phone", "category_id": 0},
    ):
        bad_resp = await client.post(PRODUCTS_URL, json=payload)
        assert_problem_details(
            bad_resp,
            status_code=422,
            title="Validation Error",
            instance=PRODUCTS_URL,
            has_invalid_params=True,
        )


@pytest.mark.asyncio
async def test_list_products_pagination_and_filters(
    client: AsyncClient,
    create_category,
    create_product,
):
    cat1 = await create_category(name="Phones")
    cat2 = await create_category(name="Clothing")

    await create_product(cat1.id, name="Alpha Phone", description="Fast phone")
    await create_product(cat1.id, name="Beta Phone", description="Camera phone")
    await create_product(cat2.id, name="Cotton Shirt", description="Soft shirt")

    page1_resp = await client.get(PRODUCTS_URL, params={"page": 1, "limit": 2})
    assert page1_resp.status_code == 200
    page1 = PaginatedResponse[ProductResponse].model_validate(page1_resp.json())
    assert page1.total == 3
    assert len(page1.items) == 2

    filtered_resp = await client.get(PRODUCTS_URL, params={"category_id": cat2.id})
    assert filtered_resp.status_code == 200
    filtered = PaginatedResponse[ProductResponse].model_validate(filtered_resp.json())
    assert filtered.total == 1
    assert filtered.items[0].name == "Cotton Shirt"

    searched_resp = await client.get(PRODUCTS_URL, params={"q": "Camera"})
    assert searched_resp.status_code == 200
    searched = PaginatedResponse[ProductResponse].model_validate(searched_resp.json())
    assert searched.total == 1
    assert searched.items[0].name == "Beta Phone"

    bad_pagination = await client.get(PRODUCTS_URL, params={"page": 0, "limit": 101})
    assert_problem_details(
        bad_pagination,
        status_code=422,
        title="Validation Error",
        instance=PRODUCTS_URL,
        has_invalid_params=True,
    )


@pytest.mark.asyncio
async def test_get_nonexistent_product_returns_404(client: AsyncClient):
    resp = await client.get(f"{PRODUCTS_URL}/999999")
    assert_problem_details(
        resp,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/999999",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_update_product_and_errors(
    client: AsyncClient,
    create_category,
    create_product,
):
    cat1 = await create_category(name="Cat1")
    cat2 = await create_category(name="Cat2")
    product = await create_product(cat1.id, name="Old Name")
    url = f"{PRODUCTS_URL}/{product.id}"

    resp = await client.patch(
        url,
        json={"name": "  New Name  ", "category_id": cat2.id},
    )
    assert resp.status_code == 200
    updated = ProductResponse.model_validate(resp.json())
    assert updated.name == "New Name"
    assert updated.category_id == cat2.id

    missing_product = await client.patch(f"{PRODUCTS_URL}/999999", json={"name": "Ghost"})
    assert_problem_details(
        missing_product,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/999999",
        has_invalid_params=False,
    )

    missing_cat = await client.patch(url, json={"category_id": 999999})
    assert_problem_details(
        missing_cat,
        status_code=404,
        title="Category Not Found",
        instance=url,
        has_invalid_params=False,
    )

    for payload in ({}, {"name": None}, {"category_id": None}, {"is_active": None}):
        bad_resp = await client.patch(url, json=payload)
        assert_problem_details(
            bad_resp,
            status_code=422,
            title="Validation Error",
            instance=url,
            has_invalid_params=True,
        )


@pytest.mark.asyncio
async def test_soft_delete_product_and_404(
    client: AsyncClient,
    create_category,
    create_product,
):
    category = await create_category()
    product = await create_product(category.id)

    del_resp = await client.delete(f"{PRODUCTS_URL}/{product.id}")
    assert del_resp.status_code == 204

    get_resp = await client.get(f"{PRODUCTS_URL}/{product.id}")
    assert_problem_details(
        get_resp,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/{product.id}",
        has_invalid_params=False,
    )

    missing_del = await client.delete(f"{PRODUCTS_URL}/999999")
    assert_problem_details(
        missing_del,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/999999",
        has_invalid_params=False,
    )


# Product Variants


@pytest.mark.asyncio
async def test_create_and_get_product_variant(
    client: AsyncClient,
    create_category,
    create_product,
):
    category = await create_category()
    product = await create_product(category.id)

    create_resp = await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={
            "sku": "  VAR-001  ",
            "price": "49.99",
            "stock_quantity": 20,
            "attributes": {"color": "black"},
        },
    )
    assert create_resp.status_code == 201
    variant = ProductVariantResponse.model_validate(create_resp.json())
    assert variant.sku == "VAR-001"
    assert variant.price == Decimal("49.99")
    assert variant.attributes == {"color": "black"}

    get_resp = await client.get(f"{PRODUCTS_URL}/{product.id}/variants/{variant.id}")
    assert get_resp.status_code == 200
    assert ProductVariantResponse.model_validate(get_resp.json()).id == variant.id


@pytest.mark.asyncio
async def test_create_variant_errors(
    client: AsyncClient,
    create_category,
    create_product,
):
    category = await create_category()
    product = await create_product(category.id)
    variants_url = f"{PRODUCTS_URL}/{product.id}/variants"

    first = await client.post(variants_url, json={"sku": "DUP-SKU", "price": "10.00"})
    assert first.status_code == 201

    dup = await client.post(variants_url, json={"sku": "DUP-SKU", "price": "20.00"})
    assert_problem_details(
        dup,
        status_code=409,
        title="Product Variant SKU Conflict",
        instance=variants_url,
        has_invalid_params=False,
    )

    missing_product = await client.post(
        f"{PRODUCTS_URL}/999999/variants",
        json={"sku": "ORPHAN", "price": "10.00"},
    )
    assert_problem_details(
        missing_product,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/999999/variants",
        has_invalid_params=False,
    )

    for payload in (
        {"sku": "   ", "price": "10.00"},
        {"sku": "NEG-PRICE", "price": "-1.00"},
        {"sku": "BAD-DEC", "price": "10.123"},
        {"sku": "NEG-STOCK", "price": "10.00", "stock_quantity": -1},
    ):
        bad_resp = await client.post(variants_url, json=payload)
        assert_problem_details(
            bad_resp,
            status_code=422,
            title="Validation Error",
            instance=variants_url,
            has_invalid_params=True,
        )


@pytest.mark.asyncio
async def test_list_product_variants_and_404(
    client: AsyncClient,
    create_category,
    create_product,
):
    category = await create_category()
    product = await create_product(category.id)

    await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={"sku": "L-1", "price": "10.00"},
    )
    await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={"sku": "L-2", "price": "20.00"},
    )

    resp = await client.get(f"{PRODUCTS_URL}/{product.id}/variants")
    assert resp.status_code == 200
    page = PaginatedResponse[ProductVariantResponse].model_validate(resp.json())
    assert page.total == 2
    assert len(page.items) == 2

    missing = await client.get(f"{PRODUCTS_URL}/999999/variants")
    assert_problem_details(
        missing,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/999999/variants",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_update_and_soft_delete_variant_and_errors(
    client: AsyncClient,
    create_category,
    create_product,
):
    category = await create_category()
    product = await create_product(category.id)

    v1_resp = await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={"sku": "UPD-1", "price": "15.00", "stock_quantity": 3},
    )
    v2_resp = await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={"sku": "UPD-2", "price": "25.00", "stock_quantity": 5},
    )
    v1 = ProductVariantResponse.model_validate(v1_resp.json())
    v2 = ProductVariantResponse.model_validate(v2_resp.json())
    v1_url = f"{PRODUCTS_URL}/{product.id}/variants/{v1.id}"

    upd_resp = await client.patch(v1_url, json={"price": "19.99", "stock_quantity": 8})
    assert upd_resp.status_code == 200
    updated = ProductVariantResponse.model_validate(upd_resp.json())
    assert updated.price == Decimal("19.99")
    assert updated.stock_quantity == 8

    dup_sku = await client.patch(v1_url, json={"sku": v2.sku})
    assert_problem_details(
        dup_sku,
        status_code=409,
        title="Product Variant SKU Conflict",
        instance=v1_url,
        has_invalid_params=False,
    )

    for payload in ({}, {"price": None}, {"attributes": None}, {"sku": "   "}):
        bad_upd = await client.patch(v1_url, json=payload)
        assert_problem_details(
            bad_upd,
            status_code=422,
            title="Validation Error",
            instance=v1_url,
            has_invalid_params=True,
        )

    del_resp = await client.delete(v1_url)
    assert del_resp.status_code == 204

    get_resp = await client.get(v1_url)
    assert_problem_details(
        get_resp,
        status_code=404,
        title="Product Variant Not Found",
        instance=v1_url,
        has_invalid_params=False,
    )

    missing_del = await client.delete(f"{PRODUCTS_URL}/{product.id}/variants/999999")
    assert_problem_details(
        missing_del,
        status_code=404,
        title="Product Variant Not Found",
        instance=f"{PRODUCTS_URL}/{product.id}/variants/999999",
        has_invalid_params=False,
    )


# Product Images


@pytest.mark.asyncio
async def test_upload_and_list_product_images_ordered(
    client: AsyncClient,
    create_category,
    create_product,
    mock_storage,
):
    mock_storage.upload.side_effect = [
        ("https://ik.imagekit.io/test/second.jpg", "ik_2"),
        ("https://ik.imagekit.io/test/first.jpg", "ik_1"),
    ]
    category = await create_category()
    product = await create_product(category.id)

    r1 = await _upload_image(client, product.id, filename="second.jpg", position=2)
    assert r1.status_code == 201
    ProductImageResponse.model_validate(r1.json())

    r2 = await _upload_image(client, product.id, filename="first.jpg", position=1)
    assert r2.status_code == 201
    ProductImageResponse.model_validate(r2.json())

    assert mock_storage.upload.await_count == 2

    resp = await client.get(f"{PRODUCTS_URL}/{product.id}/images")
    assert resp.status_code == 200
    items = [ProductImageResponse.model_validate(item) for item in resp.json()]
    assert len(items) == 2
    assert items[0].imagekit_file_id == "ik_1"
    assert items[1].imagekit_file_id == "ik_2"


@pytest.mark.asyncio
async def test_upload_image_errors(
    client: AsyncClient,
    create_category,
    create_product,
    mock_storage,
):
    missing_prod = await _upload_image(client, 999999)
    assert_problem_details(
        missing_prod,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/999999/images",
        has_invalid_params=False,
    )
    mock_storage.upload.assert_not_awaited()

    category = await create_category()
    product = await create_product(category.id)
    images_url = f"{PRODUCTS_URL}/{product.id}/images"

    neg_pos = await _upload_image(client, product.id, position=-1)
    assert_problem_details(
        neg_pos,
        status_code=422,
        title="Validation Error",
        instance=images_url,
        has_invalid_params=True,
    )

    missing_file = await client.post(images_url, data={"position": "0"})
    assert_problem_details(
        missing_file,
        status_code=422,
        title="Validation Error",
        instance=images_url,
        has_invalid_params=True,
    )

    mock_storage.upload.side_effect = StorageErrorException("ImageKit upload failed.")
    storage_fail = await _upload_image(client, product.id)
    assert_problem_details(
        storage_fail,
        status_code=502,
        title="Storage Service Error",
        detail="ImageKit upload failed.",
        instance=images_url,
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_update_and_delete_product_image(
    client: AsyncClient,
    create_category,
    create_product,
    mock_storage,
):
    mock_storage.upload.return_value = ("https://ik.imagekit.io/test/img.jpg", "ik_img")
    category = await create_category()
    product = await create_product(category.id)

    created = await _upload_image(client, product.id, alt_text="Old alt")
    assert created.status_code == 201
    img = ProductImageResponse.model_validate(created.json())
    img_url = f"{PRODUCTS_URL}/{product.id}/images/{img.id}"

    upd_resp = await client.patch(img_url, json={"alt_text": "  New alt  ", "position": 2})
    assert upd_resp.status_code == 200
    updated = ProductImageResponse.model_validate(upd_resp.json())
    assert updated.alt_text == "New alt"
    assert updated.position == 2

    for payload in ({}, {"image_url": "ftp://bad"}, {"position": -1}, {"position": None}):
        bad_upd = await client.patch(img_url, json=payload)
        assert_problem_details(
            bad_upd,
            status_code=422,
            title="Validation Error",
            instance=img_url,
            has_invalid_params=True,
        )

    mock_storage.delete.reset_mock()
    del_resp = await client.delete(img_url)
    assert del_resp.status_code == 204
    mock_storage.delete.assert_awaited_once_with("ik_img")

    list_resp = await client.get(f"{PRODUCTS_URL}/{product.id}/images")
    assert list_resp.status_code == 200
    assert list_resp.json() == []

    missing_del = await client.delete(f"{PRODUCTS_URL}/{product.id}/images/999999")
    assert_problem_details(
        missing_del,
        status_code=404,
        title="Product Image Not Found",
        instance=f"{PRODUCTS_URL}/{product.id}/images/999999",
        has_invalid_params=False,
    )


@pytest.mark.asyncio
async def test_delete_product_image_storage_failure_does_not_rollback_db(
    client: AsyncClient,
    create_category,
    create_product,
    mock_storage,
):
    mock_storage.upload.return_value = ("https://ik.imagekit.io/test/img2.jpg", "ik_img_fail")
    mock_storage.delete.side_effect = Exception("ImageKit timeout")
    category = await create_category()
    product = await create_product(category.id)

    created = await _upload_image(client, product.id, filename="img2.jpg")
    assert created.status_code == 201
    img_id = ProductImageResponse.model_validate(created.json()).id

    del_resp = await client.delete(f"{PRODUCTS_URL}/{product.id}/images/{img_id}")
    assert del_resp.status_code == 204

    list_resp = await client.get(f"{PRODUCTS_URL}/{product.id}/images")
    assert list_resp.status_code == 200
    assert list_resp.json() == []


# Product Cards


@pytest.mark.asyncio
async def test_list_product_cards_pagination(
    client: AsyncClient,
    create_category,
    create_product,
    mock_storage,
):
    mock_storage.upload.side_effect = [
        ("https://ik.imagekit.io/test/card1.jpg", "card_ik_1"),
        ("https://ik.imagekit.io/test/card2.jpg", "card_ik_2"),
    ]
    cat1 = await create_category(name="Phones")
    cat2 = await create_category(name="Laptops")

    p1 = await create_product(cat1.id, name="Phone Alpha", description="Fast phone")
    p2 = await create_product(cat1.id, name="Phone Beta", description="Camera phone")
    await create_product(cat2.id, name="Laptop Pro", description="Work laptop")

    await client.post(
        f"{PRODUCTS_URL}/{p1.id}/variants",
        json={
            "sku": "CARD-P1-V1",
            "price": "499.99",
            "stock_quantity": 7,
            "attributes": {"color": "black"},
        },
    )
    await _upload_image(client, p1.id, filename="card1.jpg", position=0)
    await _upload_image(client, p2.id, filename="card2.jpg", position=0)

    resp = await client.get(f"{PRODUCTS_URL}/cards", params={"page": 1, "limit": 2})
    assert resp.status_code == 200
    page = PaginatedResponse[ProductCardResponse].model_validate(resp.json())
    assert page.total == 3
    assert page.page == 1
    assert page.limit == 2
    assert len(page.items) == 2

    first_card = page.items[0]
    assert first_card.id == p1.id
    assert first_card.name == "Phone Alpha"
    assert first_card.category_id == cat1.id
    assert first_card.image_urls == ["https://ik.imagekit.io/test/card1.jpg"]
    assert first_card.variant_prices == [Decimal("499.99")]
    assert first_card.variant_stock_quantities == [7]
    assert first_card.variant_attributes == [{"color": "black"}]
    assert first_card.variant_is_active == [True]


@pytest.mark.asyncio
async def test_get_product_card_by_id(
    client: AsyncClient,
    create_category,
    create_product,
    mock_storage,
):
    mock_storage.upload.side_effect = [
        ("https://ik.imagekit.io/test/second.jpg", "single_ik_2"),
        ("https://ik.imagekit.io/test/first.jpg", "single_ik_1"),
    ]
    category = await create_category(name="Accessories")
    product = await create_product(
        category.id,
        name="Wireless Headphones",
        description="Noise cancelling",
    )

    v1_resp = await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={
            "sku": "CARD-S-1",
            "price": "199.99",
            "stock_quantity": 10,
            "attributes": {"color": "black"},
        },
    )
    assert v1_resp.status_code == 201
    v2_resp = await client.post(
        f"{PRODUCTS_URL}/{product.id}/variants",
        json={
            "sku": "CARD-S-2",
            "price": "149.99",
            "stock_quantity": 0,
            "attributes": {"color": "white"},
            "is_active": False,
        },
    )
    assert v2_resp.status_code == 201

    img1 = await _upload_image(client, product.id, filename="second.jpg", position=2)
    assert img1.status_code == 201
    img2 = await _upload_image(client, product.id, filename="first.jpg", position=0)
    assert img2.status_code == 201

    resp = await client.get(f"{PRODUCTS_URL}/cards/{product.id}")
    assert resp.status_code == 200
    card = ProductCardResponse.model_validate(resp.json())
    assert card.id == product.id
    assert card.name == "Wireless Headphones"
    assert card.description == "Noise cancelling"
    assert card.is_active is True
    assert card.category_id == category.id
    assert card.image_urls == [
        "https://ik.imagekit.io/test/first.jpg",
        "https://ik.imagekit.io/test/second.jpg",
    ]
    assert card.variant_prices == [Decimal("199.99"), Decimal("149.99")]
    assert card.variant_stock_quantities == [10, 0]
    assert card.variant_attributes == [{"color": "black"}, {"color": "white"}]
    assert card.variant_is_active == [True, False]


@pytest.mark.asyncio
async def test_get_nonexistent_product_card_returns_404(client: AsyncClient):
    resp = await client.get(f"{PRODUCTS_URL}/cards/999999")
    assert_problem_details(
        resp,
        status_code=404,
        title="Product Not Found",
        instance=f"{PRODUCTS_URL}/cards/999999",
        has_invalid_params=False,
    )
