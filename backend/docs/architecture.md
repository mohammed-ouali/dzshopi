# Architecture Overview

The DzShopi backend is a **modular monolith** built with FastAPI, SQLAlchemy 2.0 (async), PostgreSQL, and Redis. Application code lives under `backend/app/` and is organized into shared infrastructure (`core/`, `middlewares/`, `shared/`) and seven domain modules (`modules/`).

> **Note:** The backend does not use a separate repository layer. Module services execute SQLAlchemy queries directly through an injected `AsyncSession`.

## System Context

```mermaid
flowchart LR
    Frontend[Frontend] -->|HTTP / JSON| API[FastAPI Backend]
    API -->|Async SQL| PostgreSQL[(PostgreSQL 16)]
    API -->|Cache / Auth State / Rate Limit| Redis[(Redis 7)]
    API -->|Image Upload / Delete| ImageKit[ImageKit]
    API -->|Password Reset Email| Resend[Resend]
```

## Internal Backend Architecture

```mermaid
flowchart TB
    Client[Client] --> CORS[CORSMiddleware]
    CORS --> Logging[RequestLoggingMiddleware]
    Logging --> App[FastAPI App - app/main.py]

    App --> Health[Health Endpoints: /health/live, /health/ready]
    App --> CentralRouter[api_router - /api prefix]

    subgraph ModuleRouters[Module Routers]
        AuthR[auth/router.py]
        UsersR[users/router.py]
        CatR[categories/router.py]
        ProdR[products/router.py]
        CartR[carts/router.py]
        OrdR[orders/router.py]
        RevR[reviews/router.py]
    end

    CentralRouter --> ModuleRouters

    subgraph Dependencies[FastAPI Dependencies]
        AuthDep[get_current_user / get_optional_user / get_admin]
        RLDep[create_rate_limiter]
        SvcDep[Module Service Providers]
    end

    ModuleRouters --> Dependencies

    subgraph Services[Module Services]
        AuthS[AuthService]
        UsersS[UserService]
        CatS[CategoryService]
        ProdS[ProductService]
        CartS[CartService]
        OrdS[OrderService]
        RevS[ReviewService]
    end

    SvcDep --> Services
    AuthS --> UsersS

    subgraph Infra[Shared Infrastructure - app/core/]
        DB[database.py - AsyncSession]
        RedisC[redis.py - Redis client]
        Cache[cache.py - CacheService]
        Email[email.py - EmailService]
        Storage[storage.py - ImageKitStorage]
        Sec[security.py - Argon2 & JWT]
    end

    Services --> Infra
    DB --> PostgreSQL[(PostgreSQL)]
    RedisC --> Redis[(Redis)]
    Cache --> RedisC
    RLDep --> RedisC
    Email --> Resend[Resend API]
    Storage --> ImageKit[ImageKit API]
```

## Request Lifecycle

Because Starlette applies middleware in reverse order of registration (`add_middleware` wraps the current app), the effective execution order for an incoming request is:

1. **`CORSMiddleware`** (added last in `app/main.py`) handles preflight `OPTIONS` requests and CORS headers for the four configured localhost origins (`http://localhost:3000`, `http://localhost:8000`, `http://localhost:5173`, `http://127.0.0.1:5173`).
2. **`RequestLoggingMiddleware`** (`app/middlewares/logging.py`) reads or generates `X-Request-ID`, stores it in `request.state.request_id` and the `request_id_var` `ContextVar`, measures execution duration, sets the `X-Request-ID` response header, and logs `2xx`/`3xx` requests (unless `request.state.error_logged` was set).
3. **Route matching & dependencies**: FastAPI validates path/query/body inputs with Pydantic and runs route-level dependencies (rate limiters, auth guards, and service factories).
4. **Service execution**: The module service performs business validation, executes async SQLAlchemy queries/transactions, and optionally interacts with Redis cache, ImageKit, or Resend.
5. **Exception handling**:
   - `DomainException` subclasses -> `domain_exception_handler` returns RFC 7807 `application/problem+json` (`ProblemDetails`), adds `WWW-Authenticate: Bearer` on `401`, and logs `>= 500` errors.
   - `RequestValidationError` -> `validation_exception_handler` returns HTTP `422` `ProblemDetails` with `invalid_params`.
   - Unhandled `Exception` -> `unhandled_exception_handler` logs the traceback with `request_id` and returns HTTP `500` `ProblemDetails` with `X-Request-ID`.

Note: Security response headers middleware is **not** currently implemented, and rate limiting is implemented as **per-route FastAPI dependencies** (not global middleware).

## Application Entry Point and Lifespan

`app/main.py` initializes logging (`setup_logging()`), creates the `FastAPI` instance, and attaches an async lifespan handler:

- **Startup**: Executes `await redis_client.ping()` to verify Redis connectivity. If Redis is unreachable at startup, the app fails to boot.
- **Shutdown**: Closes the Redis connection cleanly via `await redis_client.aclose()`.

It also imports `app.core.models` so SQLAlchemy registers all ORM models on `Base.metadata`, and registers two root-level health probes outside the `/api` prefix:

- `GET /health/live` — returns `{"status": "healthy"}` with no dependency checks.
- `GET /health/ready` — executes `SELECT 1` on PostgreSQL and `PING` on Redis; returns HTTP `503` `ProblemDetails` on failure.

## Core Infrastructure (`app/core/`)

| File | Responsibility |
|---|---|
| `config.py` | Pydantic `Settings` class loading 17 required environment variables from `.env`. |
| `database.py` | Async SQLAlchemy engine (`pool_pre_ping=True`), `SessionLocal` (`expire_on_commit=False`), `Base`, and `get_db()` dependency. |
| `models.py` | Central model import module ensuring all ORM models are registered on `Base.metadata`. |
| `redis.py` | Module-level `redis_client` (`decode_responses=True`) and `get_redis()` dependency. |
| `cache.py` | `CacheService` wrapper around Redis with `get`, `set` (default TTL 60s), `invalidate_product_cards`, and `invalidate_categories`, swallowing exceptions and logging them. |
| `rate_limiter.py` | `RateLimiter` and `create_rate_limiter()` factory executing an atomic Redis Lua `INCR`/`EXPIRE` script per client IP. |
| `security.py` | Argon2 password hashing (`pwdlib`), JWT creation/decoding (`PyJWT`), and SHA-256 hashing for password reset tokens. |
| `email.py` | `EmailService` sending password reset emails via Resend inside `asyncio.to_thread`. |
| `storage.py` | `ImageKitStorage` uploading and deleting product images inside `asyncio.to_thread`, raising `StorageErrorException` (`502`). |
| `exceptions.py` | `DomainException` base class and shared HTTP exceptions (`401`, `403`, `429`, `502`). |
| `exception_handlers.py` | `ProblemDetails` schema and handlers for domain, validation, and unhandled exceptions. |
| `logging.py` | `setup_logging()` with `RequestIdFilter`, minimum `INFO` level, stdout stream handler, and suppression of verbose library loggers. |

## Shared Components (`app/shared/`)

| File | Responsibility |
|---|---|
| `enums.py` | `OrderStatus(StrEnum)` with 6 states: `PENDING`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`. |
| `model_mixins.py` | `TimestampMixin` adding timezone-aware `created_at` and `updated_at` columns with `server_default=func.now()` and `onupdate=func.now()`. |
| `pagination.py` | Generic `PaginatedResponse[T]` model (`items`, `total`, `page`, `limit`). |

## Domain Modules (`app/modules/`)

Each module follows a consistent layout of `router.py`, `service.py`, `schemas.py`, `dependencies.py`, `exceptions.py`, and (except `auth`) `models.py`.

| Module | Prefix | Primary Responsibilities |
|---|---|---|
| `auth` | `/api/auth` | Registration, login, JWT refresh rotation, logout revocation, forgot/reset password, and auth dependencies (`get_current_user`, `get_optional_user`, `get_admin`). |
| `users` | `/api/users` | Authenticated profile retrieval/update/password change/deactivation, and admin user listing, inspection, activation, and deactivation. |
| `categories` | `/api/categories` | Public/admin category reads (Redis-cached), admin CRUD, and cascading deactivation of products and variants. |
| `products` | `/api/products` | Public product cards (Redis-cached), admin product/variant CRUD and lifecycle, and ImageKit image upload/delete with validation. |
| `carts` | `/api/carts` | Per-user persistent shopping cart CRUD (registered users only). |
| `orders` | `/api/orders` | Guest and registered checkout with row-level locking, order listing/detail, pending cancellation, and admin status transitions. |
| `reviews` | `/api/reviews` | Verified-purchase product reviews, public/admin listing, owner updates, and owner/admin deactivation. |

## Dependency Injection

FastAPI `Depends()` wires all cross-cutting dependencies into routers:

- `get_db` yields a request-scoped `AsyncSession`.
- `get_redis` returns the shared `redis_client`.
- `get_cache_service` builds `CacheService(redis)`.
- `get_email_service` builds `EmailService()`.
- `get_storage` (in `app/modules/products/dependencies.py`) returns the singleton `storage` (`ImageKitStorage`).
- Module providers (`get_auth_service`, `get_user_service`, `get_category_service`, `get_product_service`, `get_cart_service`, `get_order_service`, `get_review_service`) compose services from those dependencies.

**Implementation nuance:** `app/modules/auth/dependencies.py` calls the module-level `redis_client.exists(...)` directly inside `_resolve_user_from_token` rather than injecting `get_redis`. In tests, `tests/conftest.py` handles this by patching `app.modules.auth.dependencies.redis_client`.

## Deployment Topology

The repository contains `backend/Dockerfile`, `backend/compose.yml` (PostgreSQL 16, Redis 7, and FastAPI backend with 4 Uvicorn workers), and `.github/workflows/ci.yml` (Ruff format/lint, Alembic migrations, pytest, and Docker build).

Reverse-proxy / TLS termination (e.g., Nginx), container registry publishing, and server deployment scripts are **not** present in this repository and are therefore unverified.
