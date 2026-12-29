# Docker and Deployment

Containerization and CI configuration are defined in `backend/Dockerfile`, `backend/compose.yml`, and `.github/workflows/ci.yml`.

## Dockerfile (`backend/Dockerfile`)

- **Base image**: `python:3.12-slim`
- **Package manager**: Copies `uv` and `uvx` from `ghcr.io/astral-sh/uv:latest`.
- **Dependencies**: Runs `uv sync --frozen --no-dev --no-install-project` using `pyproject.toml` and `uv.lock`.
- **Non-root user**: Creates `appuser` (UID `10001`), chowns `/app`, and runs as `USER appuser`.
- **Exposed port**: `8000`
- **Startup command**:
  ```dockerfile
  CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4", "--no-access-log"]
  ```
- **Access logs**: Uvicorn's built-in access log is disabled (`--no-access-log`) because `RequestLoggingMiddleware` emits structured request logs with `request_id`.

## Docker Compose (`backend/compose.yml`)

| Service | Image / Build | Port Mapping | Volume | Health Check |
|---|---|---|---|---|
| `postgres` | `postgres:16-alpine` | Internal only (`5432`) | `pgdata:/var/lib/postgresql/data` | `pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}` (`5s` interval, `3s` timeout, `5` retries) |
| `redis` | `redis:7-alpine` | Internal only (`6379`) | `redisdata:/data` | `redis-cli ping` (`5s` interval, `3s` timeout, `5` retries) |
| `backend` | Build `./Dockerfile` (`backend:latest`) | `8000:8000` | None | None defined in Compose |

`backend` uses `depends_on` with `condition: service_healthy` for both `postgres` and `redis`, and all services use `restart: unless-stopped`.

### Required Variables for Compose

`compose.yml` fails interpolation unless these six variables are set in the environment or `backend/.env`:

- `IMAGEKIT_PUBLIC_KEY`
- `IMAGEKIT_PRIVATE_KEY`
- `IMAGEKIT_URL_ENDPOINT`
- `SECRET_KEY`
- `RESEND_API_KEY`
- `FRONTEND_URL`

All other variables have defaults inside `compose.yml` (see [Configuration](configuration.md)).

### Common Commands

Run from `backend/`:

```bash
# Build and start all services in the background
docker compose up --build -d

# Apply Alembic migrations (not run automatically on container startup)
docker compose exec backend alembic upgrade head

# View logs
docker compose logs -f
docker compose logs -f backend

# Stop services (preserve volumes)
docker compose down

# Stop services and delete volumes (destructive)
docker compose down -v
```

### Runtime Notes

- `backend/compose.yml` does **not** define a `healthcheck` for the `backend` service, even though `/health/live` and `/health/ready` exist.
- `Dockerfile` does **not** run `alembic upgrade head` automatically before starting Uvicorn.
- `backend` connects to PostgreSQL over `postgres:5432` and Redis over `redis://redis:6379/0` inside the default Compose network.

## CI Workflow (`.github/workflows/ci.yml`)

Triggered on `push` and `pull_request` to `main` or `master`. Two jobs run in parallel:

1. **`quality` (Code Quality and Tests)** — Ubuntu runner with `postgres:16-alpine` and `redis:7-alpine` service containers:
   - Installs `uv` and Python `3.12`.
   - `uv sync --frozen`
   - `uv run ruff format --check .`
   - `uv run ruff check .`
   - `uv run alembic upgrade head`
   - `uv run pytest -v`
2. **`docker` (Docker Build)** — Ubuntu runner:
   - `docker build -t dzshopi-backend:ci ./backend`

## Unverified / Not Present in Repository

- Reverse proxy / TLS termination (e.g., Nginx or Traefik).
- Container registry publishing step in GitHub Actions.
- Production hosting, backup, secrets management, and CD deployment manifests.
- `docker compose up` was not executed during this documentation audit.
