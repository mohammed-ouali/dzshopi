# DzShopi

**DzShopi is a full-stack e-commerce platform built around a modular monolith FastAPI backend, PostgreSQL, Redis, and a React frontend.**

Customers can browse products across categories, explore SKU-based product variants, manage shopping carts, and place cash-on-delivery orders. The backend follows a guest-first model: guests can browse and place orders without creating an account, while registered users gain persisted carts, order history, self-service order cancellation for pending orders, and verified-purchase product reviews.

## Tech Stack

**Frontend**

![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-339933?style=for-the-badge&logo=nodedotjs&logoColor=white)

**Backend**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![Alembic](https://img.shields.io/badge/Alembic-333333?style=for-the-badge)

**Database & Storage**

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![ImageKit](https://img.shields.io/badge/ImageKit-2563EB?style=for-the-badge)

**Deployment & Infrastructure**

![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)

## Key Implemented Capabilities

- **Authentication and accounts**: Registration (with automatic cart creation), login, Argon2 password hashing, JWT access/refresh tokens (`HS256` by default), single-use refresh token rotation via Redis `SET ... NX EX`, logout revocation, and password reset via SHA-256-hashed Redis tokens and Resend email delivery.
- **Role-based authorization**: Guest, authenticated user, and admin (`is_admin`) access tiers enforced via FastAPI dependencies.
- **Catalog management**: Categories, products, SKU-specific variants with JSONB attributes, activation/deactivation lifecycles, filtering, search, sorting, pagination, and public product cards.
- **Image management**: Product image upload and deletion backed by ImageKit, with a 5 MiB size limit, magic-byte validation (JPEG, PNG, GIF, WebP), and compensating deletion on database failure.
- **Carts and checkout**: One persistent cart per registered user, active-variant checks, guest and registered checkout, cash-on-delivery orders with a fixed `500.00` delivery fee, Algerian phone number validation, and row-level locking (`SELECT ... FOR UPDATE`) to prevent overselling.
- **Orders and inventory**: Six-state order enum (`PENDING`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`), historical price/attribute snapshots on `order_items`, user cancellation of pending orders, and automatic stock restoration/deduction when transitioning to or from `CANCELLED`.
- **Reviews**: One review per `(user_id, product_id)` for products the user has previously ordered, rating constraint (`1..5`), owner-only content edits, and user/admin soft deactivation.
- **Redis caching and rate limiting**: Read-through caching for product cards and categories with a 60-second TTL, graceful fallback on Redis cache errors, and atomic Lua-based IP rate limiting on auth and order-creation endpoints.
- **Error handling and observability**: RFC 7807 `application/problem+json` error responses (`ProblemDetails`), `X-Request-ID` propagation via `contextvars`, structured request logging, and `/health/live` and `/health/ready` probes.

## Architecture Overview

The backend is structured as a modular monolith using FastAPI routers, dependency injection, service classes, and SQLAlchemy 2.0 async ORM models directly (there is no separate repository layer). Shared cross-cutting concerns live in `app/core/`, `app/middlewares/`, and `app/shared/`.

```mermaid
flowchart LR
    Client[Client] --> MW[CORS + RequestLoggingMiddleware]
    MW --> API[FastAPI App & /api Router]
    API --> Services[Module Services]
    Services --> PG[(PostgreSQL)]
    Services --> Redis[(Redis)]
    Services --> ImageKit[ImageKit]
    Services --> Resend[Resend]
```

See [Architecture](backend/docs/architecture.md) for the full request lifecycle, middleware pipeline, and module boundaries.

## Project Structure

```text
dzshopi/
├── .github/workflows/ci.yml        # Backend CI (ruff, migrations, pytest, docker build)
├── README.md                       # Project landing page
├── frontend/                       # React + Vite + Tailwind CSS frontend
└── backend/
    ├── alembic/                    # Async Alembic environment and 5 migrations
    ├── alembic.ini
    ├── app/
    │   ├── main.py                 # FastAPI app, lifespan, health checks, middleware
    │   ├── api/router.py           # Central /api router aggregator
    │   ├── core/                   # Config, DB, Redis, cache, rate limiter, security, email, storage, logging, errors
    │   ├── middlewares/            # RequestLoggingMiddleware
    │   ├── shared/                 # OrderStatus enum, TimestampMixin, PaginatedResponse
    │   └── modules/                # auth, users, categories, products, carts, orders, reviews
    ├── docs/                       # Detailed backend documentation
    ├── tests/                      # Unit tests (tests/unit) and integration tests (tests/integration)
    ├── Dockerfile
    ├── compose.yml                 # PostgreSQL, Redis, and backend services
    ├── pyproject.toml              # Project dependencies, Ruff, and pytest config
    └── uv.lock
```

## Prerequisites

- **Git** — repository management.
- **Python 3.12+** — backend runtime (`requires-python = ">=3.12"`).
- **uv** — Python dependency and environment management.
- **PostgreSQL 16** — primary relational database (local install or Docker).
- **Redis 7** — caching, token revocation/reset state, and rate limiting (local install or Docker).
- **Node.js** — frontend development and build tooling.
- **Docker & Docker Compose** — optional containerized local stack.

## Local Development

### 1. Clone the repository

```bash
git clone https://github.com/mohammed-ouali/dzshopi.git
cd dzshopi
```

### 2. Backend setup

```bash
cd backend
uv sync
```

Copy the environment template and configure your local values:

```bash
cp .env.example .env
```

Apply database migrations and start the development server:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

## Environment Configuration

All backend settings are loaded via Pydantic Settings in `backend/app/core/config.py` from `backend/.env` or the process environment. Every field in `Settings` is required (no code-level defaults).

See [Configuration](backend/docs/configuration.md) for the complete reference of all 17 environment variables, types, and Compose defaults.

## Docker

From the `backend/` directory, ensure a `.env` file (or exported environment variables) supplies the required variables (`IMAGEKIT_PUBLIC_KEY`, `IMAGEKIT_PRIVATE_KEY`, `IMAGEKIT_URL_ENDPOINT`, `SECRET_KEY`, `RESEND_API_KEY`, `FRONTEND_URL`), then run:

```bash
cd backend
docker compose up --build -d
```

Run Alembic migrations against the running database container (the container `CMD` does not run migrations automatically):

```bash
docker compose exec backend alembic upgrade head
```

Useful commands:

```bash
# View service logs
docker compose logs -f

# Stop services
docker compose down
```

See [Docker and Deployment](backend/docs/docker-and-deployment.md) for ports, volumes, health checks, and CI build details.

## Database Migrations

Run from `backend/`:

```bash
# Apply all pending migrations
uv run alembic upgrade head

# Create a new autogenerated migration
uv run alembic revision --autogenerate -m "describe_change"

# Roll back one migration
uv run alembic downgrade -1
```

## Running Tests and Linting

Run from `backend/` (matching `.github/workflows/ci.yml`):

```bash
# Formatting check
uv run ruff format --check .

# Linting
uv run ruff check .

# Full test suite (requires a reachable PostgreSQL instance; uses FakeRedis and mocks)
uv run pytest -v

# Unit tests only (no database required)
uv run pytest tests/unit -v
```

See [Testing](backend/docs/testing.md) for fixtures, database truncation strategy, `FakeRedis` behavior, and verified test output.

## API Documentation

With the backend running locally on port `8000`:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`
- **Health endpoints**: `GET /health/live` and `GET /health/ready`

See [API Reference](backend/docs/api-reference.md) for the full list of 63 implemented endpoints, authentication requirements, and schemas.

## Documentation

| Document | Description |
|---|---|
| [Architecture](backend/docs/architecture.md) | Layered architecture, middleware pipeline, dependency injection, module boundaries, and request lifecycle. |
| [API Reference](backend/docs/api-reference.md) | Complete reference for all 63 FastAPI endpoints, parameters, auth requirements, and error format. |
| [Authentication](backend/docs/authentication.md) | Registration, login, JWT lifecycle, refresh rotation, logout revocation, password reset, and RBAC. |
| [Database](backend/docs/database.md) | Entity–relationship diagram, tables, relationships, deletion policies, constraints, indexes, and migrations. |
| [Caching and Rate Limiting](backend/docs/caching-and-rate-limiting.md) | Redis client setup, cache keys, TTL, invalidation, fallback behavior, and Lua rate-limit policies. |
| [Business Logic](backend/docs/business-logic.md) | Cart, checkout, inventory locking, order lifecycle, category/product cascading, and review workflows. |
| [Configuration](backend/docs/configuration.md) | All `Settings` environment variables, validation rules, and external service integration config. |
| [Testing](backend/docs/testing.md) | Test layout, fixtures, PostgreSQL test database strategy, `FakeRedis`, and verified results. |
| [Docker and Deployment](backend/docs/docker-and-deployment.md) | Dockerfile, Compose services, health checks, volumes, CI pipeline, and runtime behavior. |
| [Security](backend/docs/security.md) | Implemented security controls and explicit limitations to address before public production deployment. |

## Project Status and Known Limitations

The backend implements the core e-commerce API across 7 modules and 63 endpoints, with CI covering Ruff formatting/linting, Alembic migrations, pytest against PostgreSQL, and Docker image builds.

Key limitations identified in the current implementation (details in [Security](backend/docs/security.md) and module docs):

- **Token revocation on password change/reset**: Changing or resetting a password does not revoke previously issued access or refresh tokens.
- **No security response headers middleware**: Headers such as `Strict-Transport-Security`, `X-Content-Type-Options`, and `Content-Security-Policy` are not added by FastAPI.
- **Hardcoded CORS origins**: `CORSMiddleware` allows only four `localhost`/`127.0.0.1` origins rather than reading `FRONTEND_URL`.
- **Hardcoded delivery fee**: Checkout applies a fixed `Decimal("500.00")` delivery fee for all orders regardless of wilaya.
- **Order status transitions**: Admin status endpoints allow transitioning between any two `OrderStatus` values (no finite state machine restriction).
- **Rate limiter trusts `request.client.host`**: No proxy-aware IP extraction, and rate limiting fails closed if Redis is unavailable.
- **Migrations not automated in Docker**: `compose.yml` does not run `alembic upgrade head` on startup.
- **Frontend deployment unverified**: `frontend/` was not audited as part of this backend documentation overhaul.
