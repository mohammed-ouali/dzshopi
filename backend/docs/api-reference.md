# API Reference

The DzShopi API exposes **63 endpoints** generated from FastAPI: 2 root health probes and 61 endpoints under the `/api` prefix across 7 domain modules.

Interactive documentation is served by FastAPI when the server is running:

- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI JSON: `/openapi.json`

## Error Response Format (RFC 7807)

All domain, validation, readiness, and unhandled errors return `application/problem+json` using `ProblemDetails` (`app/core/exception_handlers.py`):

```json
{
  "type": "about:blank",
  "title": "Validation Error",
  "status": 422,
  "detail": "The request body or parameters failed validation.",
  "instance": "/api/auth/login",
  "invalid_params": [
    { "name": "body->email", "reason": "value is not a valid email address" }
  ]
}
```

- `invalid_params` is included on HTTP `422` validation errors.
- `WWW-Authenticate: Bearer` is added to `401 Unauthorized` responses from domain exceptions.
- `Retry-After: <window_seconds>` is added to `429 Too Many Requests` responses.
- `X-Request-ID` is echoed on responses via `RequestLoggingMiddleware` (and explicitly included on `500` responses).

## Pagination Format

Paginated endpoints return `PaginatedResponse[T]` (`app/shared/pagination.py`):

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "limit": 10
}
```

Common query parameters: `page` (`>= 1`, default `1`) and `limit` (`1..100`, default `10`).

## Authentication Tiers

- **Public**: No token required.
- **Optional**: Guest allowed; if `Authorization: Bearer <token>` is provided, it must be valid.
- **User**: Requires a valid, non-revoked access token for an active user (`get_current_user`).
- **Admin**: Requires a valid access token for an active user with `is_admin=True` (`get_admin`).

---

## Health

| Method | Path | Auth | Status | Description |
|---|---|---|---|---|
| `GET` | `/health/live` | Public | `200` | Liveness probe returning `{"status": "healthy"}`. |
| `GET` | `/health/ready` | Public | `200` / `503` | Executes `SELECT 1` on PostgreSQL and `PING` on Redis. |

---

## Auth (`/api/auth`)

| Method | Path | Auth | Rate Limit | Request Body | Success | Errors |
|---|---|---|---|---|---|---|
| `POST` | `/api/auth/register` | Public | `5/60s` | `RegisterRequest` (`first_name`, `last_name`, `email`, `password`) | `201` `TokenResponse` | `409`, `422`, `429` |
| `POST` | `/api/auth/login` | Public | `5/60s` | `LoginRequest` (`email`, `password`) | `200` `TokenResponse` | `401`, `422`, `429` |
| `POST` | `/api/auth/refresh` | Public | None | `RefreshRequest` (`refresh_token`) | `200` `TokenResponse` | `401`, `422` |
| `POST` | `/api/auth/logout` | User | None | `LogoutRequest` (`refresh_token`) | `204` | `401`, `422` |
| `POST` | `/api/auth/forgot-password` | Public | `3/60s` | `ForgotPasswordRequest` (`email`) | `202` `{"message": ...}` | `422`, `429` |
| `POST` | `/api/auth/reset-password` | Public | `5/60s` | `ResetPasswordRequest` (`token`, `new_password`) | `204` | `401`, `422`, `429` |

`TokenResponse`: `{ "access_token": str, "refresh_token": str, "token_type": "bearer" }`.

---

## Users (`/api/users`)

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/users/profile` | User | — | `200` `UserResponse` | `401`, `404` |
| `PATCH` | `/api/users/profile` | User | `UserUpdate` (`first_name?`, `last_name?`, non-empty) | `200` `UserResponse` | `401`, `404`, `422` |
| `PATCH` | `/api/users/me/password` | User | `ChangePasswordRequest` (`current_password`, `new_password`) | `204` | `401`, `404`, `422` |
| `POST` | `/api/users/profile/deactivate` | User | — | `204` | `401`, `404` |
| `GET` | `/api/users` | Admin | Query: `page`, `limit`, `q`, `sort_by` (`id`, `first_name`, `last_name`, `email`, `is_active`), `order` (`asc`/`desc`), `is_active` (default `true`) | `200` `PaginatedResponse[UserResponse]` | `401`, `403`, `422` |
| `GET` | `/api/users/{user_id}` | Admin | Path: `user_id` | `200` `UserResponse` (active users only) | `401`, `403`, `404` |
| `POST` | `/api/users/{user_id}/deactivate` | Admin | Path: `user_id` | `204` | `401`, `403`, `404` |
| `POST` | `/api/users/{user_id}/activate` | Admin | Path: `user_id` | `204` | `401`, `403`, `404` |

`UserResponse`: `id`, `first_name`, `last_name`, `email`, `is_active`, `created_at`, `updated_at` (`is_admin` is not exposed).

---

## Categories (`/api/categories`)

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/categories` | Optional | Active only for guest/user; active + inactive for admin. | `200` `list[CategoryResponse]` | `422` |
| `GET` | `/api/categories/{category_id}` | Optional | Path: `category_id`. Admins can view inactive categories. | `200` `CategoryResponse` | `404` |
| `POST` | `/api/categories` | Admin | `CategoryCreate` (`name`, `description?`, `is_active=true`) | `201` `CategoryResponse` | `401`, `403`, `409`, `422` |
| `PATCH` | `/api/categories/{category_id}` | Admin | `CategoryUpdate` (`name?`, `description?`, non-empty) | `200` `CategoryResponse` | `401`, `403`, `404`, `409`, `422` |
| `POST` | `/api/categories/{category_id}/deactivate` | Admin | Path: `category_id`. Cascades to products and variants. | `204` | `401`, `403`, `404` |
| `POST` | `/api/categories/{category_id}/activate` | Admin | Path: `category_id`. | `204` | `401`, `403`, `404` |

---

## Products (`/api/products`)

### Public Product Cards

| Method | Path | Auth | Parameters | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/products/cards` | Optional | Query: `page`, `limit`, `q`, `category_id`, `sort_by` (`id`, `name`, `created_at`, `updated_at`), `order` (`asc`/`desc`) | `200` `PaginatedResponse[ProductCardResponse]` | `422` |
| `GET` | `/api/products/cards/{product_id}` | Optional | Path: `product_id` | `200` `ProductCardResponse` | `404` |

`ProductCardResponse`: `id`, `name`, `description`, `category_id`, `image_urls`, `variant_stock_quantities`, `variant_prices`, `variant_attributes`. Only active products and active variants are included.

### Admin Products

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/products` | Admin | Query: `page`, `limit`, `q`, `category_id`, `sort_by`, `order` (returns active products; `is_active` is not exposed as a query parameter) | `200` `PaginatedResponse[ProductResponse]` | `401`, `403`, `422` |
| `GET` | `/api/products/{product_id}` | Admin | Path: `product_id` | `200` `ProductResponse` | `401`, `403`, `404` |
| `POST` | `/api/products` | Admin | `ProductCreate` (`name`, `category_id`, `description?`, `is_active=true`) | `201` `ProductResponse` | `401`, `403`, `404`, `422` |
| `PATCH` | `/api/products/{product_id}` | Admin | `ProductUpdate` (`name?`, `category_id?`, `description?`) | `200` `ProductResponse` | `401`, `403`, `404`, `422` |
| `POST` | `/api/products/{product_id}/deactivate` | Admin | Path: `product_id`. Cascades to variants and reviews. | `204` | `401`, `403`, `404` |
| `POST` | `/api/products/{product_id}/activate` | Admin | Path: `product_id`. Restores reviews if category is active. | `204` | `401`, `403`, `404` |

### Admin Product Variants

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/products/{product_id}/variants` | Admin | Path: `product_id`; Query: `page`, `limit` (returns active variants; `is_active` is not exposed as a query parameter) | `200` `PaginatedResponse[ProductVariantResponse]` | `401`, `403`, `404`, `422` |
| `GET` | `/api/products/{product_id}/variants/{variant_id}` | Admin | Path: `product_id`, `variant_id` | `200` `ProductVariantResponse` | `401`, `403`, `404` |
| `POST` | `/api/products/{product_id}/variants` | Admin | `ProductVariantCreate` (`sku`, `price >= 0`, `stock_quantity >= 0`, `attributes={}`, `is_active=true`) | `201` `ProductVariantResponse` | `401`, `403`, `404`, `409`, `422` |
| `PATCH` | `/api/products/{product_id}/variants/{variant_id}` | Admin | `ProductVariantUpdate` (`sku?`, `price?`, `stock_quantity?`, `attributes?`) | `200` `ProductVariantResponse` | `401`, `403`, `404`, `409`, `422` |
| `POST` | `/api/products/{product_id}/variants/{variant_id}/deactivate` | Admin | Path: `product_id`, `variant_id` | `204` | `401`, `403`, `404` |
| `POST` | `/api/products/{product_id}/variants/{variant_id}/activate` | Admin | Path: `product_id`, `variant_id` | `204` | `401`, `403`, `404`, `409` |

### Admin Product Images

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/products/{product_id}/images` | Admin | Path: `product_id` | `200` `list[ProductImageResponse]` | `401`, `403`, `404` |
| `POST` | `/api/products/{product_id}/images` | Admin | `multipart/form-data`: `file` (max 5 MiB; JPEG/PNG/GIF/WebP), `alt_text?`, `position=0` (`>= 0`) | `201` `ProductImageResponse` | `400`, `401`, `403`, `404`, `413`, `422`, `502` |
| `DELETE` | `/api/products/{product_id}/images/{image_id}` | Admin | Path: `product_id`, `image_id` | `204` | `401`, `403`, `404` |

---

## Carts (`/api/carts`)

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/carts/me` | User | — | `200` `CartResponse` | `401`, `404` |
| `POST` | `/api/carts/me/items` | User | `CartItemAdd` (`product_variant_id > 0`, `quantity > 0`, default `1`) | `201` `CartItemResponse` | `401`, `404`, `422` |
| `PATCH` | `/api/carts/me/items/{item_id}` | User | Path: `item_id`; Body: `CartItemUpdate` (`quantity > 0`) | `200` `CartItemResponse` | `401`, `404`, `422` |
| `DELETE` | `/api/carts/me/items/{item_id}` | User | Path: `item_id` | `204` | `401`, `404` |
| `DELETE` | `/api/carts/me/items` | User | — | `204` | `401`, `404` |

---

## Orders (`/api/orders`)

| Method | Path | Auth | Rate Limit | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|---|
| `GET` | `/api/orders` | Admin | None | Query: `page`, `limit`, `user_id`, `status` (`OrderStatus`), `sort_by` (`id`, `created_at`, `status`, default `created_at`), `order` (default `desc`) | `200` `PaginatedResponse[OrderResponse]` | `401`, `403`, `422` |
| `GET` | `/api/orders/me` | User | None | Query: `page`, `limit`, `status`, `sort_by`, `order` | `200` `PaginatedResponse[OrderResponse]` | `401`, `422` |
| `GET` | `/api/orders/user/{user_id}` | Admin | None | Path: `user_id`; Query: `page`, `limit`, `status`, `sort_by`, `order` | `200` `PaginatedResponse[OrderResponse]` | `401`, `403`, `422` |
| `GET` | `/api/orders/{order_id}` | User | None | Path: `order_id` (owner or admin only; non-owner gets `404`) | `200` `OrderDetailResponse` | `401`, `404` |
| `POST` | `/api/orders` | Optional | `10/60s` | `OrderCreate` (`first_name?`, `last_name?`, `customer_phone`, `wilaya`, `delivery_desk`, `items?`) | `201` `OrderResponse` | `404`, `409`, `422`, `429` |
| `POST` | `/api/orders/{order_id}/cancel` | Optional | None | Path: `order_id` (guests get `403`; users only `PENDING`; admins any) | `200` `OrderResponse` | `401`, `403`, `404`, `409` |
| `POST` | `/api/orders/{order_id}/confirm` | Admin | None | Path: `order_id` | `200` `OrderResponse` | `401`, `403`, `404`, `409` |
| `POST` | `/api/orders/{order_id}/process` | Admin | None | Path: `order_id` | `200` `OrderResponse` | `401`, `403`, `404`, `409` |
| `POST` | `/api/orders/{order_id}/ship` | Admin | None | Path: `order_id` | `200` `OrderResponse` | `401`, `403`, `404`, `409` |
| `POST` | `/api/orders/{order_id}/deliver` | Admin | None | Path: `order_id` | `200` `OrderResponse` | `401`, `403`, `404`, `409` |
| `POST` | `/api/orders/{order_id}/pend` | Admin | None | Path: `order_id` | `200` `OrderResponse` | `401`, `403`, `404`, `409` |

`customer_phone` must be exactly 10 digits matching Algerian landline/mobile prefixes `^0[2567]\d{8}$` (spaces and hyphens are stripped during validation after the Pydantic `min_length=10, max_length=10` check).

---

## Reviews (`/api/reviews`)

| Method | Path | Auth | Parameters / Body | Success | Errors |
|---|---|---|---|---|---|
| `GET` | `/api/reviews` | Admin | Query: `is_active`, `product_id`, `user_id`, `rating` (`1..5`) | `200` `list[ReviewResponse]` | `401`, `403`, `422` |
| `GET` | `/api/reviews/product/{product_id}` | Optional | Path: `product_id`; Query: `is_active` (admin only; non-admins always see active only) | `200` `list[ReviewResponse]` | `404`, `422` |
| `GET` | `/api/reviews/user/{user_id}` | Admin | Path: `user_id`; Query: `is_active` | `200` `list[ReviewResponse]` | `401`, `403`, `404`, `422` |
| `GET` | `/api/reviews/{review_id}` | Optional | Path: `review_id` (inactive visible only to admins) | `200` `ReviewResponse` | `404` |
| `POST` | `/api/reviews` | User | `ReviewCreate` (`product_id > 0`, `rating` `1..5`, `comment?`) | `201` `ReviewResponse` | `401`, `403`, `404`, `409`, `422` |
| `PATCH` | `/api/reviews/{review_id}` | User | Path: `review_id`; Body: `ReviewUpdate` (`rating?`, `comment?`, owner only) | `200` `ReviewResponse` | `401`, `403`, `404`, `422` |
| `POST` | `/api/reviews/{review_id}/deactivate` | User | Path: `review_id` (owner or admin) | `204` | `401`, `403`, `404` |
| `POST` | `/api/reviews/{review_id}/activate` | Admin | Path: `review_id` (requires active user and active product) | `204` | `401`, `403`, `404` |
