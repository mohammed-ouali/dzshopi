# Configuration

All backend configuration is managed by `Settings` (`app/core/config.py`) using `pydantic-settings`. Values are loaded from `backend/.env` (falling back to `.env` in the current working directory) and process environment variables, with `extra="ignore"`.

**Every field in `Settings` is required** and has no Python-level default value. Missing any variable causes startup to fail with a Pydantic validation error.

## Environment Variables

| Variable | Python Type | `.env.example` Value | `compose.yml` Default / Rule | Purpose |
|---|---|---|---|---|
| `APP_NAME` | `str` | `DzShopi` | `DzShopi` | API title prefix (`{APP_NAME} API`). |
| `DEBUG` | `bool` | `true` | `false` | FastAPI debug flag and SQLAlchemy SQL `echo`. |
| `VERSION` | `str` | `0.1.0` | `0.1.0` | Application version setting (note: `FastAPI(version="0.1.0")` is currently hardcoded in `app/main.py`). |
| `DATABASE_URL` | `str` | `postgresql+asyncpg://postgres:postgres@localhost:5432/dzshopi` | Constructed from `POSTGRES_*` pointing to host `postgres:5432` | Async SQLAlchemy / Alembic database URL. |
| `POSTGRES_DB` | `str` | *(not listed in `.env.example`)* | `dzshopi` | PostgreSQL database name (used by Compose & required by `Settings`). |
| `POSTGRES_USER` | `str` | *(not listed in `.env.example`)* | `postgres` | PostgreSQL username (used by Compose & required by `Settings`). |
| `POSTGRES_PASSWORD` | `str` | *(not listed in `.env.example`)* | `postgres` | PostgreSQL password (used by Compose & required by `Settings`). |
| `REDIS_URL` | `str` | `redis://localhost:6379/0` | `redis://redis:6379/0` | Redis connection URL for cache, rate limits, and auth state. |
| `IMAGEKIT_PUBLIC_KEY` | `str` | placeholder | Required (`:?Required`) | ImageKit public key. |
| `IMAGEKIT_PRIVATE_KEY` | `str` | placeholder | Required (`:?Required`) | ImageKit private key used by `ImageKitStorage`. |
| `IMAGEKIT_URL_ENDPOINT` | `str` | placeholder | Required (`:?Required`) | ImageKit delivery URL endpoint. |
| `SECRET_KEY` | `str` | placeholder | Required (`:?Required`) | Signing key for JWT access and refresh tokens. |
| `ALGORITHM` | `str` | `HS256` | `HS256` | JWT signing algorithm passed to `PyJWT`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `int` | `30` | `30` | Lifetime of issued access tokens in minutes. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `int` | `7` | `7` | Lifetime of issued refresh tokens in days. |
| `RESEND_API_KEY` | `str` | placeholder | Required (`:?Required`) | API key for sending password reset emails via Resend. |
| `FRONTEND_URL` | `str` | `http://localhost:5173` | Required (`:?Required`) | Base URL used to build password reset links (`{FRONTEND_URL}/reset-password?token=...`). |

> **Configuration discrepancies verified in the codebase:**
> 1. `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` are **required** in `Settings` (`app/core/config.py`), but are omitted from `backend/.env.example`. Copying `.env.example` to `.env` without adding those three variables will cause startup and Alembic to fail.
> 2. `settings.version` is required, but `app/main.py` passes the literal `"0.1.0"` to `FastAPI(version="0.1.0")`.
> 3. `app/core/config.py` does not define an `APP_ENV` field, even though `.env.example`, `compose.yml`, and `.github/workflows/ci.yml` set `APP_ENV`. It is silently ignored due to `extra="ignore"`.
> 4. `FRONTEND_URL` is used only for password reset links; `CORSMiddleware` in `app/main.py` hardcodes four localhost origins.

## Test-Only Environment Variable

| Variable | Default | Purpose |
|---|---|---|
| `TEST_DATABASE_URL` | Derived from `DATABASE_URL` with path replaced by `/dzshopi_test` | Target PostgreSQL database URL used by `tests/conftest.py`. |

## External Service Notes

- **ImageKit** (`app/core/storage.py`): Initializes `ImageKit(private_key=settings.imagekit_private_key)`. Uploads go to the `/products` folder. `IMAGEKIT_PUBLIC_KEY` and `IMAGEKIT_URL_ENDPOINT` are required by `Settings` even though `ImageKitStorage` only passes `private_key` to the SDK client.
- **Resend** (`app/core/email.py`): Sets `resend.api_key = settings.resend_api_key` and sends password reset emails from the hardcoded address `DzShopi <onboarding@resend.dev>`.
