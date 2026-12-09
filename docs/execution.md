# DzShopi — Backend Execution Plan

## Phase 1 — Authentication & User Account Security

### Task 1.1 — Implement Authentication Schemas, Service & Dependencies
Implement `RegisterRequest`, `LoginRequest`, `TokenResponse`, and `RefreshRequest` schemas in `auth/schemas.py`. Implement `AuthService` (`register`, `login`, `refresh`) using Argon2 password verification, JWT access/refresh token generation, and active-user checks, plus `get_current_user` and `get_optional_user` dependencies in `auth/dependencies.py`.

### Task 1.2 — Expose Auth Router & Enforce `/users/me` Access Control
Wire `POST /auth/register`, `POST /auth/login`, and `POST /auth/refresh` into `api/v1/router.py`. Update `users/router.py` to expose authenticated `GET /users/me`, `PATCH /users/me`, and `DELETE /users/me` endpoints, and remove or restrict unauthenticated `/users` and `/users/{user_id}` routes so user records and account mutations are protected.

### Task 1.3 — Update API Documentation for Auth & Users
Document authentication request/response schemas, token types, error codes, and `/users/me` self-service endpoints in `docs/api.md`.

### Task 1.4 — Authentication & User Security Tests and Edge Cases
Write integration tests in `tests/integration/test_auth.py` and `tests/integration/test_users.py` covering registration, login, token refresh, and self-service account operations.
- **Required tests:**
  - `POST /auth/register` returning `201` with valid credentials.
  - `POST /auth/login` returning `200` with access and refresh tokens.
  - `POST /auth/refresh` returning a new token pair on a valid refresh token.
  - `GET /users/me`, `PATCH /users/me`, and `DELETE /users/me` returning expected status codes with a valid Bearer token.
- **Edge cases to cover:**
  - Duplicate email registration (`409`).
  - Wrong password, unknown email, or deactivated/inactive user on login (`401`).
  - Expired token, malformed token, missing `Authorization` header, or using an access token on `/auth/refresh` (`401`).
  - Deactivated user attempting to refresh tokens or call `/users/me` (`401`).
  - Unauthenticated access to `/users/me` and unauthenticated/unauthorized access to `/users` or `/users/{user_id}` (`401` / `403`).
  - Invalid email format or weak/missing password payload (`422`).

---

## Phase 2 — Carts, Orders & Atomic Checkout

### Task 2.1 — Implement Cart Domain & Endpoints
Build `carts` schemas, exceptions, repository, service, and router (`GET /cart`, `POST /cart/items`, `PATCH /cart/items/{item_id}`, `DELETE /cart/items/{item_id}`, `DELETE /cart`, `POST /cart/merge`) wired into `api/v1/router.py`. Auto-create the user's cart on first item addition, validate active variants and parent products, enforce stock limits, and support merging guest items into an authenticated cart.

### Task 2.2 — Add Guest Order Token & Alembic Migration
Add `guest_token` to `orders/models.py`, generate an Alembic migration for the schema change, and update `docs/database.md` with the updated column, index/uniqueness constraint, and ER diagram.

### Task 2.3 — Implement Transactional Checkout & Order Endpoints
Build `orders` schemas, exceptions, repository, service, and router (`POST /orders`, `GET /orders`, `GET /orders/{order_id}`). Support authenticated checkout from the user's cart and guest checkout from submitted items with customer/delivery fields (`first_name`, `last_name`, `customer_phone`, `wilaya`, `delivery_desk`, `notes`). Lock variants in deterministic ID order (`SELECT ... FOR UPDATE`) within one transaction to verify active state and stock, decrement inventory, snapshot product name, variant attributes, unit price, and order totals, and clear the authenticated user's cart upon order creation.

### Task 2.4 — Document Cart & Order Contracts
Update `docs/api.md` with cart, cart-merge, guest/authenticated checkout, and order retrieval endpoints, query parameters, and error responses.

### Task 2.5 — Cart, Migration & Checkout Tests and Edge Cases
Write integration tests in `tests/integration/test_carts.py` and `tests/integration/test_orders.py` and verify Alembic migration upgrade/downgrade behavior.
- **Required tests:**
  - Alembic `upgrade head`, `downgrade -1`, and `upgrade head` succeeding cleanly.
  - Cart item add, quantity update, single item delete, cart clear, and guest-to-user cart merge.
  - Authenticated checkout creating an order, decrementing variant stock, snapshotting item data, and clearing the user cart.
  - Guest checkout returning an order with a `guest_token` and retrieving it via `GET /orders/{order_id}?token=<guest_token>`.
  - Authenticated user listing orders via `GET /orders` and viewing owned orders via `GET /orders/{order_id}`.
- **Edge cases to cover:**
  - Unauthenticated access to `/cart/*` or `GET /orders` (`401`).
  - Adding or merging an inactive variant, inactive product, or non-existent variant ID (`400` / `404` / `409`).
  - Requesting or merging quantity greater than available `stock_quantity` (`409`), including summing existing cart quantity plus incoming quantity.
  - Checkout with an empty cart or empty guest item list (`400` / `422`).
  - Concurrent or back-to-back orders competing for the last units of stock (preventing negative stock or race conditions).
  - Modifying product name or price after checkout without mutating historical `OrderItem` snapshots.
  - Accessing another user's order or passing an invalid/wrong `guest_token` (`401` / `403` / `404`).

---

## Phase 3 — Reviews & Wishlists

### Task 3.1 — Implement Reviews Module & Endpoints
Build `reviews` schemas, exceptions, repository, service, and router (`GET /products/{product_id}/reviews`, `POST /products/{product_id}/reviews`, `PATCH /products/{product_id}/reviews/{review_id}`, `DELETE /products/{product_id}/reviews/{review_id}`) wired into `api/v1/router.py`. Enforce one review per user per product, validate rating bounds (`1` to `5`), and restrict edits/deletes to the review author.

### Task 3.2 — Implement Wishlists Module & Endpoints
Build `wishlists` schemas, exceptions, repository, service, and router (`GET /wishlist`, `POST /wishlist/items`, `DELETE /wishlist/items/{item_id}`) wired into `api/v1/router.py`. Auto-create a user wishlist when adding the first item, prevent duplicate products in the same wishlist, and enforce authentication and item ownership.

### Task 3.3 — Document Review & Wishlist Endpoints
Update `docs/api.md` with review and wishlist routes, payloads, pagination details, and error status codes.

### Task 3.4 — Reviews & Wishlists Tests and Edge Cases
Write integration tests in `tests/integration/test_reviews.py` and `tests/integration/test_wishlists.py`.
- **Required tests:**
  - Listing paginated product reviews (`GET /products/{product_id}/reviews`).
  - Creating (`POST`), updating (`PATCH`), and deleting (`DELETE`) a review as an authenticated user.
  - Listing wishlist items (`GET /wishlist`), adding a product (`POST /wishlist/items`), and removing an item (`DELETE /wishlist/items/{item_id}`).
- **Edge cases to cover:**
  - Unauthenticated requests to write/edit/delete reviews or access/modify `/wishlist` (`401`).
  - Submitting a second review for the same product by the same user (`409`).
  - Submitting a review rating less than `1` or greater than `5` (`422`).
  - Editing or deleting another user's review (`403`) or modifying a nonexistent review/product (`404`).
  - Adding the same product twice to a wishlist (`409`) or deleting another user's / nonexistent wishlist item (`403` / `404`).

---

## Phase 4 — Middleware, Redis & Background Jobs (ARQ)

### Task 4.1 — Implement Middleware Stack & Structured Logging
Configure `CORSMiddleware` using `allowed_origins` from `Settings` with credential support. Add a security headers middleware setting `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=()`. Implement `app/core/logging.py` to generate/propagate `X-Request-ID` and log structured request method, path, status code, and duration in milliseconds in a deterministic middleware order.

### Task 4.2 — Add Redis Rate Limiting & Response Caching
Add `redis` (`redis:7-alpine`) to `docker-compose.yml` and `REDIS_URL` to `Settings` and `.env.example`. Configure rate limiting on `/auth/*` and general API endpoints (with clean test-environment bypass/override support). Implement async Redis cache-aside caching (`app/core/cache.py`) for category and product read endpoints with cache invalidation whenever categories, products, variants, or product images change.

### Task 4.3 — Configure ARQ Worker & Async/Scheduled Jobs
Add `arq` to `backend/pyproject.toml`, create `app/worker.py` (`WorkerSettings`), and add the `arq-worker` service to `docker-compose.yml`. Implement:
- Order confirmation email job enqueued after `OrderService.create_order()` commits (with `SMTP_*` and `FROM_EMAIL` settings).
- Scheduled job cleaning up orphaned ImageKit `file_id`s from partial upload failures.
- Scheduled low-stock alert job identifying active variants below a configurable stock threshold.

### Task 4.4 — Middleware, Redis & ARQ Tests and Edge Cases
Write tests covering CORS, security headers, request IDs, rate limiting, cache invalidation, and background jobs.
- **Required tests:**
  - CORS headers on allowed origins and security headers on responses.
  - `X-Request-ID` returned in response headers and echoed when supplied in request headers.
  - Rate limiter returning `429` after exceeding configured request thresholds.
  - Cache hit on repeated `GET /categories` and `GET /products` requests, followed by cache invalidation after create/update/delete mutations.
  - ARQ order confirmation email job enqueueing and execution, ImageKit orphan cleanup job, and low-stock check job.
- **Edge cases to cover:**
  - Disallowed origin on CORS preflight/requests not receiving permissive wildcard/origin reflection.
  - Rate limit counter expiration/reset window and test mode not flaking unrelated integration tests.
  - Stale cache prevention when nested product variants or images are updated or deleted.
  - Order creation still succeeding or recording failure cleanly if email enqueueing fails, and worker retry behavior on transient SMTP or ImageKit errors.
  - Zero active variants or zero orphaned files handled without crashing scheduled cron jobs.

---

## Phase 5 — CI/CD & Production Deployment

### Task 5.1 — Configure GitHub Actions CI Pipeline
Create `.github/workflows/ci.yml` to run on pushes and pull requests to `main`, executing `ruff check .`, `ruff format --check .`, Alembic `upgrade head` / `downgrade -1` / `upgrade head` against PostgreSQL, and `pytest --cov=app --cov-fail-under=85` with PostgreSQL and Redis services.

### Task 5.2 — Tune Database Connection Pool & Production Config
Configure SQLAlchemy engine pool parameters (`pool_size=10`, `max_overflow=5`, `pool_timeout=30`, `pool_pre_ping=True`) in `app/core/database.py` and create `.env.production.example` documenting production `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `ALLOWED_ORIGINS`, `IMAGEKIT_*`, `SMTP_*`, and `DEBUG=false`.

### Task 5.3 — Configure Production Stack, Reverse Proxy & CD Workflow
Create `docker-compose.prod.yml` (`nginx`, `api`, `postgres`, `redis`, `arq-worker` with healthchecks and persistent volumes), Nginx reverse proxy configuration with HTTP-to-HTTPS redirect and TLS certificate support, and `.github/workflows/deploy.yml` to build/push container images to `ghcr.io`, deploy to the target host, and run `alembic upgrade head` after CI passes.

### Task 5.4 — Pipeline, Migration & Production Smoke Tests and Edge Cases
Verify CI workflow checks, migration safety, container health, and end-to-end production readiness.
- **Required tests:**
  - CI pipeline passing `ruff check .`, `ruff format --check .`, Alembic forward/backward migration checks, and `pytest` with coverage at or above `85%`.
  - Production stack health checks (`/health/live` and `/health/ready` returning `200` over HTTPS).
  - End-to-end smoke check against deployed API covering catalog reads, auth, cart/checkout, and worker execution with production CORS origins.
- **Edge cases to cover:**
  - Coverage dropping below `85%` failing the CI gate.
  - Non-reversible Alembic migration failing `downgrade -1` in CI before reaching production.
  - Stale or dropped database connections in pool handled via `pool_pre_ping=True` and `pool_timeout=30`.
  - Missing or insecure production secrets (`DEBUG=true`, weak `SECRET_KEY`, missing `ALLOWED_ORIGINS`) caught before deployment.
  - Nginx returning proper `502`/`503` or healthcheck failure if `api` or `postgres` fails to start rather than serving broken traffic.