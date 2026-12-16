# DzShopi — Backend Roadmap

A high-level, phase-by-phase roadmap to take the DzShopi backend from foundation to production readiness.

```mermaid
flowchart LR
    P1["Phase 1\nFoundation &\nTest Harness"]
    P2["Phase 2\nCatalog\n(Categories & Products)"]
    P3["Phase 3\nUsers &\nAuthentication"]
    P4["Phase 4\nMiddleware &\nObservability"]
    P5["Phase 5\nRate\nLimiting"]
    P6["Phase 6\nRedis\nCaching"]
    P7["Phase 7\nCarts"]
    P8["Phase 8\nOrders &\nCheckout"]
    P9["Phase 9\nReviews &\nWishlists"]
    P10["Phase 10\nBackground\nJobs"]
    P11["Phase 11\nCI/CD &\nHardening"]
    P12["Phase 12\nProduction\nDeployment"]

    P1 --> P2 --> P3
    P3 --> P4 --> P5 --> P6
    P3 --> P7 --> P8 --> P9
    P8 --> P10
    P6 --> P11
    P9 --> P11
    P10 --> P11 --> P12
```

---

## Phase Overview

| Phase | Focus | Status |
|---|---|---|
| **Phase 1** | Foundation, Docker & Test Harness | **Done** *(test compose deferred to CI/Phase 11)* |
| **Phase 2** | Catalog (Categories, Products & ImageKit) | **Done** *(upload rollback test pending)* |
| **Phase 3** | Users & Authentication | **In Progress** *(Auth + Users CRUD + 30 tests done; `/users/me` hardening pending)* |
| **Phase 4** | Middleware & Observability | **Planned** |
| **Phase 5** | Rate Limiting | **Planned** |
| **Phase 6** | Redis Response Caching | **Planned** |
| **Phase 7** | Carts | **Models Only** |
| **Phase 8** | Orders & Atomic Checkout | **Models Only** |
| **Phase 9** | Reviews & Wishlists | **Models Only** |
| **Phase 10** | Background Jobs | **Planned** |
| **Phase 11** | CI/CD & Production Hardening | **Planned** |
| **Phase 12** | Production Deployment | **Planned** |

---

## Phase 1 — Foundation, Docker & Test Harness

**Status:** Done *(isolated test compose file deferred)*

- **What we will implement:**
  A containerized development environment, async database connectivity, database schema migrations, centralized error handling (RFC 7807 `ProblemDetails`), health probes (`/health/live`, `/health/ready`), linting, and an isolated async integration test harness.
- **Why:**
  Establishes reproducible local environments, enforces consistent API error contracts from day one, and guarantees every subsequent module is verified against a real PostgreSQL instance with transaction rollback isolation.
- **Tech Stack:**
  FastAPI, Python 3.12, `uv`, PostgreSQL 16, SQLAlchemy 2 (async), `asyncpg`, Alembic, Docker (multi-stage `Dockerfile`) & Docker Compose, Pytest, `pytest-asyncio`, `httpx` (`ASGITransport`), Ruff.
- **How to implement it:**
  Run PostgreSQL and the FastAPI app via `docker-compose.yml` using a multi-stage `Dockerfile` (`base`, `dev`, `test`, `production`). Override `get_db` in `conftest.py` with a per-test rolled-back `AsyncSession` so tests remain fast, isolated, and deterministic.

---

## Phase 2 — Catalog (Categories, Products & Object Storage)

**Status:** Done *(upload/rollback integration test remaining)*

- **What we will implement:**
  Full CRUD for categories, products, product variants (SKUs, pricing, stock, JSONB attributes), and product images, including pagination, search, sorting, activation filtering (`is_active`), and external image storage.
- **Why:**
  The catalog is the core of the e-commerce platform. Separating variants from products supports flexible attributes (size, color, specs) without rigid schema changes, while offloading image binaries keeps the database and API lightweight.
- **Tech Stack:**
  FastAPI, SQLAlchemy (async + `selectinload`/`joinedload`), PostgreSQL JSONB, ImageKit (`imagekitio` SDK), `python-multipart`.
- **How to implement it:**
  Follow the modular monolith pattern (`Router → Service → Repository`) with soft deactivation for categories, products, and variants. Wrap the synchronous ImageKit SDK in `asyncio.to_thread` inside a storage adapter, and handle partial failures explicitly (delete DB record before storage on removal; clean up orphaned ImageKit uploads if DB persistence fails).

---

## Phase 3 — Users & Authentication

**Status:** In Progress *(Core Auth + Users CRUD + 30 unit/integration tests done; `/users/me` self-service boundary pending)*

- **What we will implement:**
  User account management, registration, login, JWT access/refresh token issuance and rotation, and reusable authentication dependencies (`get_current_user` for protected routes and `get_optional_user` for guest-first routes).
- **Why:**
  Supports DzShopi's guest-first model—allowing anonymous browsing and checkout while enabling authenticated features like saved carts, order history, wishlists, and product reviews—without exposing user PII on unauthenticated endpoints.
- **Tech Stack:**
  `pwdlib` with Argon2 (`Argon2Hasher`), PyJWT, FastAPI `HTTPBearer`, Pydantic `EmailStr`.
- **How to implement it:**
  Hash passwords with Argon2 before persistence, issue short-lived access tokens and longer-lived refresh tokens with explicit `type` claims, and validate active user status on both token refresh and request authentication. Restrict user management to authenticated `/users/me` self-service routes.

---

## Phase 4 — Middleware & Observability

**Status:** Planned

- **What we will implement:**
  Cross-Origin Resource Sharing (CORS), HTTP security headers, `X-Request-ID` correlation, and structured request/performance logging across all API traffic.
- **Why:**
  Centralizes cross-cutting HTTP concerns outside business modules: prevents browser cross-origin blocks, hardens responses against clickjacking/MIME-sniffing, and gives every request a traceable ID and latency metric for debugging production issues.
- **Tech Stack:**
  FastAPI/Starlette `CORSMiddleware`, custom ASGI/BaseHTTPMiddleware, Python `logging` (structured JSON/key-value format), UUID4.
- **How to implement it:**
  Configure `ALLOWED_ORIGINS` via Pydantic `Settings`, implement `core/logging.py` to record method, path, status code, duration (ms), and `X-Request-ID`, and register middleware in `main.py` in deterministic order: CORS → Request ID & Logging → Security Headers.

---

## Phase 5 — Rate Limiting

**Status:** Planned

- **What we will implement:**
  IP-based request throttling at the API boundary with stricter limits on authentication endpoints (`/auth/login`, `/auth/register`, `/auth/refresh`) than general catalog/browsing endpoints.
- **Why:**
  Protects the backend against brute-force credential stuffing, token abuse, and accidental or malicious traffic spikes before requests hit PostgreSQL.
- **Tech Stack:**
  Redis 7 (`redis:7-alpine`), `slowapi` with Redis storage backend.
- **How to implement it:**
  Add a `redis` service to `docker-compose.yml` and `REDIS_URL` to `Settings`. Attach `slowapi` limiter middleware/decorators using per-route thresholds (e.g., 5 req/min on auth routes, 120 req/min on general API) and return standardized `429 Too Many Requests` responses.

---

## Phase 6 — Redis Response Caching

**Status:** Planned

- **What we will implement:**
  Cache-aside response caching for read-heavy, public catalog endpoints (`GET /categories`, `GET /products`, `GET /products/{id}`) with automatic invalidation on catalog mutations.
- **Why:**
  Catalog browsing accounts for the majority of read traffic. Caching serialized responses in Redis reduces PostgreSQL query load and improves p95 response times while keeping inventory and pricing fresh via targeted invalidation.
- **Tech Stack:**
  Redis 7, `redis.asyncio`, JSON/Pydantic serialization.
- **How to implement it:**
  Build a `core/cache.py` abstraction keyed by `dzshopi:{resource}:{params_hash}` with short TTLs (2–5 minutes). Read from Redis in the service layer on cache hit; on create/update/delete of categories, products, variants, or images, invalidate the affected resource keys.

---

## Phase 7 — Carts

**Status:** Models Only

- **What we will implement:**
  Server-persisted shopping carts for authenticated users (1:1), item add/update/remove/clear operations, stock and activation validation, and a merge endpoint (`POST /cart/merge`) to sync client-side guest carts upon login.
- **Why:**
  Preserves DzShopi's guest-first experience (guests keep carts in `localStorage` with zero server friction) while giving logged-in customers cross-device persistence and seamless transition into checkout.
- **Tech Stack:**
  FastAPI, SQLAlchemy (async), PostgreSQL (`carts` and `cart_items` with unique `(cart_id, product_variant_id)` constraints).
- **How to implement it:**
  Auto-create a user's cart on first item addition. Validate that the target `product_variant` (and parent product) is active and that requested quantities never exceed `stock_quantity`. On `POST /cart/merge`, upsert incoming guest items into the server cart within a single transaction.

---

## Phase 8 — Orders & Atomic Checkout

**Status:** Models Only *(requires Alembic migration for `guest_token`)*

- **What we will implement:**
  Cash-on-Delivery (COD) order placement for both guests and authenticated users, atomic stock validation and decrement, immutable purchase-time snapshots (`order_items`), authenticated order history, and secure token-based guest order tracking.
- **Why:**
  Checkout is the highest-risk business flow: concurrent orders must never oversell inventory, historical orders must remain accurate even if product names or prices change later, and guest orders must not be enumerable by ID alone.
- **Tech Stack:**
  FastAPI, SQLAlchemy (async row-level locking), PostgreSQL transactions & check constraints, Alembic, UUID4 guest tokens.
- **How to implement it:**
  Add a `guest_token` column to `orders` via Alembic. During `create_order`, resolve items from the DB cart (authenticated) or request body (guest), lock target variants in deterministic ID order using `SELECT ... FOR UPDATE` to prevent deadlocks, verify stock and active status, decrement `stock_quantity`, snapshot `product_name`/`variant_attributes`/`unit_price`, clear the user's cart if authenticated, and commit atomically.

---

## Phase 9 — Reviews & Wishlists

**Status:** Models Only

- **What we will implement:**
  Authenticated product reviews (one per user per product, 1–5 rating, author-only edit/delete, public paginated listing) and authenticated wishlists (auto-created per user, unique saved products).
- **Why:**
  Drives customer trust and retention for registered accounts while enforcing strict ownership boundaries and database-level integrity constraints.
- **Tech Stack:**
  FastAPI, SQLAlchemy (async), PostgreSQL unique & check constraints.
- **How to implement it:**
  Expose nested review routes under `/products/{product_id}/reviews` and user-scoped routes under `/wishlist`. Enforce author ownership (`403`) in the service layer and rely on PostgreSQL unique constraints (`(user_id, product_id)` and `(wishlist_id, product_id)`) to prevent duplicates (`409`).

---

## Phase 10 — Background Jobs

**Status:** Planned

- **What we will implement:**
  An asynchronous worker process handling order confirmation emails after checkout, scheduled cleanup of orphaned ImageKit files, and daily low-stock admin alerts.
- **Why:**
  Decouples slow or failure-prone external I/O (SMTP/email APIs, storage cleanup) from HTTP request lifecycles so checkout responses stay fast and transient third-party failures can be retried safely.
- **Tech Stack:**
  `arq` (async Redis task queue), Redis 7, SMTP / transactional email provider (`aiosmtplib` or HTTP API), Docker Compose (`arq-worker` service).
- **How to implement it:**
  Define `WorkerSettings` in `app/worker.py` connected to `REDIS_URL` and run it as a separate `arq-worker` container. Enqueue `send_order_confirmation` only after the order transaction commits, and schedule daily ARQ cron jobs for ImageKit orphan cleanup and low-stock threshold checks with retry/dead-letter logging.

---

## Phase 11 — CI/CD & Production Hardening

**Status:** Planned

- **What we will implement:**
  Automated lint/test/coverage gates on every PR, reversible migration verification, database connection pool tuning, production environment templates (`.env.production.example`), and automated container build/deploy pipelines.
- **Why:**
  Prevents regressions, broken migrations, and misconfigured connection pools from reaching production, and makes deployments repeatable and zero-touch.
- **Tech Stack:**
  GitHub Actions, GitHub Container Registry (`ghcr.io`), Ruff, Pytest (`pytest-cov` ≥ 85%), Alembic, SQLAlchemy connection pooling.
- **How to implement it:**
  Configure `.github/workflows/ci.yml` with PostgreSQL and Redis service containers to run `ruff check`, `ruff format --check`, `alembic upgrade head` / `downgrade -1` / `upgrade head`, and `pytest --cov=app --cov-fail-under=85`. Configure `deploy.yml` to build and push the `production` Docker image to `ghcr.io` on `main` pushes. Tune `database.py` pooling (`pool_size`, `max_overflow`, `pool_timeout`, `pool_pre_ping`).

---

## Phase 12 — Production Deployment

**Status:** Planned

- **What we will implement:**
  Production hosting of the FastAPI API, ARQ worker, PostgreSQL, Redis, and Nginx reverse proxy with HTTPS/TLS termination and automated SSL renewal.
- **Why:**
  Exposes a secure, TLS-encrypted, resilient production API with persistent data volumes and isolated internal networking (only ports 80/443 publicly reachable).
- **Tech Stack:**
  Oracle Cloud Infrastructure (`VM.Standard.A1.Flex`, Ubuntu), Docker & `docker-compose.prod.yml`, Nginx (`nginx:alpine`), Let's Encrypt (Certbot), Uvicorn (multi-worker `production` stage).
- **How to implement it:**
  Provision the VM with ports 80/443 open, deploy the stack via `docker-compose.prod.yml` (`nginx`, `api`, `arq-worker`, `postgres`, `redis` with persistent volumes and healthchecks), proxy `/api` and `/health` through Nginx to `http://api:8000`, enforce HTTP → HTTPS redirects with Certbot auto-renewal, and verify `/health/live` and `/health/ready` over HTTPS.
