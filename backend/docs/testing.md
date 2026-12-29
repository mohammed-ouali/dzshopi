# Testing

The test suite uses **pytest** with **pytest-asyncio** (`asyncio_mode = "auto"`, session-scoped event loop configured in `backend/pyproject.toml`).

## Structure

```text
backend/tests/
├── conftest.py                         # Fixtures, FakeRedis, mock services, test DB lifecycle
├── unit/
│   └── test_security.py                # 8 tests: Argon2 hashing and JWT create/decode/expiry/type
└── integration/
    ├── test_auth.py                    # 9 tests: register, login, refresh rotation, logout, reset, headers
    ├── test_carts.py                   # 2 tests: cart CRUD, ownership, inactive variants
    ├── test_categories.py              # 3 tests: CRUD/activation, RBAC, cache fallback
    ├── test_orders.py                  # 4 tests: checkout, rollback, guest rules, cancellation/transitions
    ├── test_products.py                # 3 tests: CRUD/filtering/pagination, caching, cache fallback
    ├── test_rate_limiting.py           # 3 tests: login 429, forgot-password 3/60s, create-order scoping
    ├── test_reviews.py                 # 1 test:  create, duplicate, update, deactivate, ownership
    └── test_users.py                   # 4 tests: profile, change password, deactivate, admin RBAC
```

Total collected tests: **37** (8 unit + 29 integration).

## Fixtures and Test Strategy (`tests/conftest.py`)

### Database Strategy

- Targets `TEST_DATABASE_URL` if set; otherwise replaces the path of `settings.database_url` with `/dzshopi_test`.
- Session-scoped `test_engine` connects to `/postgres` via `asyncpg`, creates `dzshopi_test` if it does not exist, then runs `Base.metadata.drop_all` and `Base.metadata.create_all` (it does **not** run Alembic migrations inside pytest; CI runs `alembic upgrade head` in a separate step).
- After each test, `db_session` executes `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` across all tables.

### Redis Substitute (`FakeRedis`)

Integration tests do **not** require a running Redis server. `FakeRedis` implements an in-memory async Redis substitute supporting:

- `ping`, `get`, `set` (with `ex` and `nx`), `exists`, `delete`, `unlink`, `scan_iter`, `pipeline(transaction=True)`, and the three Lua scripts used by DzShopi (`INCR`+`EXPIRE` rate limiter, forgot-password replacement, and reset-password atomic consume).
- Lazy TTL expiration via `time.monotonic()`.

### External Service Mocks

- `mock_email_service`: `AsyncMock` replacing `get_email_service`.
- `mock_storage`: `AsyncMock` replacing `get_storage`, returning `("https://cdn.example.com/img.png", "file_123")` on upload.
- `client` fixture overrides `get_db`, `get_redis`, `get_email_service`, and `get_storage`, and patches `app.modules.auth.dependencies.redis_client` with `fake_redis`.

### Data Factories

`conftest.py` provides `make_user`, `auth_headers`, `make_category`, `make_product`, and `make_variant` fixtures for concise test setup.

## Commands

Run from `backend/`:

```bash
# Run full suite (requires PostgreSQL reachable at DATABASE_URL / TEST_DATABASE_URL)
uv run pytest -v

# Run unit tests only (no database required)
uv run pytest tests/unit -v

# Run with coverage
uv run pytest --cov=app

# Lint and formatting checks (matching CI)
uv run ruff check .
uv run ruff format --check .
```

## Verified Execution Results

Executed locally on `2026-12-29` (Windows, Python `3.12.15`, `pytest-9.1.1`):

- `uv run ruff check .` — **All checks passed!**
- `uv run ruff format --check .` — **84 files already formatted**
- `uv run pytest -v` — **37 passed in 46.95s** (8 unit, 29 integration)

Note: Code coverage percentage (`--cov=app`) was not measured during this audit.

## Testing Gaps

- No tests run against a real Redis instance.
- No dedicated integration tests for `GET /health/live` or `GET /health/ready`.
- No dedicated integration tests for product image upload/deletion validation (`400`, `413`, magic bytes, compensating delete) — `mock_storage` exists but is not exercised by an image upload test file.
- No concurrency tests validating `SELECT ... FOR UPDATE` behavior under parallel checkout requests.
- `test_engine` uses `Base.metadata.create_all` rather than Alembic migrations, so migration bugs (such as `8a06f453ebdb` lacking a `server_default` on a non-empty table) are not caught by pytest alone.
