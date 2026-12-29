# Caching and Rate Limiting

DzShopi uses **Redis 7** (via `redis.asyncio`) for three distinct workloads:

1. Read-through response caching (`app/core/cache.py`)
2. Atomic IP-based rate limiting (`app/core/rate_limiter.py`)
3. Auth token state — refresh consumption, access revocation, and password reset tokens (documented in [Authentication](authentication.md))

## Redis Client Setup

`app/core/redis.py` creates a single shared client at import time:

```python
redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
)
```

- Exposed to FastAPI dependencies through `get_redis()`.
- Verified during startup (`await redis_client.ping()`) and closed on shutdown (`await redis_client.aclose()`) in `app/main.py`.
- Checked on every `GET /health/ready` call.

## Response Caching (`CacheService`)

`CacheService` (`app/core/cache.py`) implements a read-through cache with a **default TTL of 60 seconds**. Neither `CategoryService` nor `ProductService` overrides this TTL.

### Cache Keys

| Resource | Key Pattern | TTL | Read Path |
|---|---|---|---|
| Category list | `categories:all:{active_key}` (`true`, `false`, or `all`) | `60s` | `CategoryService.get_all` |
| Single category | `categories:{category_id}` | `60s` | `CategoryService.get_by_id` |
| Product card list | `product_cards:list:{params_json}` | `60s` | `ProductService.get_product_cards` |
| Single product card | `product_cards:{product_id}` | `60s` | `ProductService.get_product_card` |

`params_json` is canonicalized with `json.dumps(..., sort_keys=True, separators=(",", ":"))` over: `page`, `limit`, `q` (trimmed & lowercased or `null`), `category_id`, `sort_by` (default `"id"`), and `order` (default `"asc"`).

For `categories:{category_id}`, both active and inactive categories can be cached; the service checks `is_admin` **after** reading the cache so non-admin callers still receive `404` for inactive categories.

### Invalidation Rules

Invalidation uses `SCAN` (`count=100`) followed by non-blocking `UNLINK`:

- `invalidate_categories()` removes all keys matching `categories:*`.
- `invalidate_product_cards()` removes all keys matching `product_cards:*`.

| Triggering Operation | Invalidated Patterns |
|---|---|
| Category create, update, deactivate, activate | `categories:*` and `product_cards:*` |
| Product create, update, deactivate, activate | `product_cards:*` |
| Product variant create, update, deactivate, activate | `product_cards:*` |
| Product image upload, delete | `product_cards:*` |

> **Known limitation (stale stock in cache):** `OrderService.create_order`, `cancel_order`, and `update_status` do **not** inject `CacheService` and do **not** invalidate `product_cards:*` when `stock_quantity` changes. Product card stock values can therefore remain stale in Redis for up to 60 seconds after checkout or cancellation.

### Cache Failure Behavior

`CacheService` **fails open**:

- `get()` catches any exception, logs it via `logger.exception`, and returns `None` so the request falls back to PostgreSQL.
- `set()`, `invalidate_product_cards()`, and `invalidate_categories()` catch and log any exception without failing the HTTP response.
- If a cached JSON payload fails Pydantic validation (`ValueError`/`TypeError`/`KeyError`), the service logs the exception and falls back to PostgreSQL.

## Rate Limiting (`RateLimiter`)

Rate limiting is implemented in `app/core/rate_limiter.py` and attached per route via FastAPI `dependencies=[Depends(...)]` (not global middleware).

### Algorithm

Each rate limiter executes a fixed-window atomic Lua script on Redis:

```lua
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

return current
```

- Key format: `rate_limit:{identifier}:{client_ip}` where `client_ip` is `request.client.host if request.client else "unknown"`.
- When `current > limit`, `RateLimitExceededException` is raised, returning:
  - Status: `429 Too Many Requests`
  - Content-Type: `application/problem+json`
  - Header: `Retry-After: <window>` (always the full window duration, not remaining seconds)

### Configured Policies

| Endpoint | Identifier | Limit | Window |
|---|---|---|---|
| `POST /api/auth/register` | `register` | `5` | `60s` |
| `POST /api/auth/login` | `login` | `5` | `60s` |
| `POST /api/auth/forgot-password` | `forgot_password` | `3` | `60s` |
| `POST /api/auth/reset-password` | `reset_password` | `5` | `60s` |
| `POST /api/orders` | `create_order` | `10` | `60s` |

All other endpoints currently have no rate limiting configured.

### Rate Limiter Limitations

- **Fails closed on Redis outage**: Unlike `CacheService`, `RateLimiter.__call__` does not catch Redis exceptions. If Redis is down, rate-limited endpoints return `500 Internal Server Error`.
- **Proxy IP handling**: Uses `request.client.host` directly without parsing `X-Forwarded-For` or `Forwarded` headers. Behind a reverse proxy without Uvicorn proxy-header configuration, all clients may share one rate-limit bucket.
- **Fixed-window bursts**: Fixed windows allow up to `2x` the configured limit across a window boundary.
