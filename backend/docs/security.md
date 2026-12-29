# Security

This document records the security controls currently implemented in the DzShopi backend and the limitations that remain.

## Implemented Controls

### Authentication and Passwords
- **Argon2 password hashing**: `pwdlib` with `Argon2Hasher` (`app/core/security.py`).
- **Typed JWT validation**: `decode_token` enforces signature verification, expiration, explicit `type` (`"access"` vs `"refresh"`), and presence of a non-empty `jti`.
- **Single-use refresh token rotation**: `SET refresh:used:{jti} "1" EX <ttl> NX` prevents replay of consumed refresh tokens.
- **Explicit logout revocation**: `POST /api/auth/logout` revokes both the access token (`access:revoked:{jti}`) and refresh token (`refresh:used:{jti}`) in a Redis transaction.
- **Password reset token hashing**: Reset tokens are generated with `secrets.token_urlsafe(32)`, stored in Redis only as SHA-256 hashes, expire after `900` seconds (15 minutes), invalidate any prior reset token for the same user, and are consumed atomically via Lua script.
- **Enumeration-resistant forgot-password response**: `POST /api/auth/forgot-password` returns HTTP `202` with the same message whether or not the email matches an active account.

### Authorization and Data Isolation
- **RBAC dependencies**: `get_current_user`, `get_optional_user`, and `get_admin` enforce active-user and `is_admin` checks (`app/modules/auth/dependencies.py`).
- **Resource ownership checks**:
  - Cart endpoints scope all lookups by the authenticated user's `cart_id`.
  - `GET /api/orders/{order_id}` and `POST /api/orders/{order_id}/cancel` restrict regular users to their own orders (returning `404` for non-owned orders).
  - `PATCH /api/reviews/{review_id}` restricts edits strictly to the review owner (`403` for everyone else, including admins).
- **Minimal user exposure**: `UserResponse` excludes `password_hash` and `is_admin`.

### Input Validation and Abuse Protection
- **Strict Pydantic validation**: Length limits, positivity checks, trimmed non-empty strings, Algerian phone format validation, and non-empty partial updates.
- **File upload validation**: 5 MiB cap (`MAX_IMAGE_SIZE_BYTES`, read with `MAX_IMAGE_SIZE_BYTES + 1` bound) and magic-byte verification for JPEG, PNG, GIF, and WebP.
- **Rate limiting**: Atomic Redis Lua fixed-window limits on `register` (`5/60s`), `login` (`5/60s`), `forgot-password` (`3/60s`), `reset-password` (`5/60s`), and `create_order` (`10/60s`).
- **Parameterization**: All database access uses SQLAlchemy ORM/Core parameterized queries.

### Infrastructure and Error Hygiene
- **Non-root container**: `Dockerfile` runs Uvicorn as `appuser` (UID `10001`).
- **Safe unhandled error responses**: `unhandled_exception_handler` returns a generic RFC 7807 message (`"An unexpected error occurred."`) without leaking stack traces.
- **Explicit CORS methods/headers**: `allow_methods` is restricted to `GET`, `POST`, `PATCH`, `DELETE`, `OPTIONS`, and `allow_headers` to `Authorization`, `Content-Type`.

## Known Limitations and Risks

| Area | Current Behavior | Risk / Impact |
|---|---|---|
| **Password change / reset** | Neither `change_password` nor `reset_password` revokes existing access or refresh tokens. | Previously stolen tokens remain valid until expiry. |
| **Refresh token reuse** | Reusing a rotated refresh token returns `401`, but does not revoke active tokens in the same family. | No automatic session termination on suspected token theft. |
| **Security response headers** | No middleware sets `HSTS`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, or `CSP`. | Must be added at the reverse proxy or FastAPI middleware layer. |
| **CORS configuration** | Hardcodes 4 `localhost`/`127.0.0.1` origins in `app/main.py` instead of reading `FRONTEND_URL`. | Deployed non-local frontends will be blocked unless updated. |
| **Rate limiter IP source** | Reads `request.client.host` directly without proxy-header awareness. | Behind a reverse proxy, all users may share one IP bucket. |
| **Rate limiter Redis failure** | Does not catch Redis exceptions (fails closed with `500`). | Redis outage takes down auth and order-creation endpoints. |
| **Order status transitions** | Admin endpoints allow arbitrary transitions between any two `OrderStatus` values. | Accidental invalid transitions (e.g., `DELIVERED` -> `PENDING`) are permitted. |
| **Email normalization** | `users.email` unique index and lookups are case-sensitive. | `User@example.com` and `user@example.com` can be registered as separate accounts. |
| **ImageKit error details** | `ImageKitStorage` wraps SDK errors as `f"Failed to upload image to storage: {exc}"` in `502` responses. | May leak internal SDK/network error details to admin callers. |
| **Test/debug defaults** | `DEBUG=true` enables SQLAlchemy `echo=True` (logs SQL statements). | Must be set to `false` outside local development. |
| **No email verification** | Newly registered accounts are immediately active (`is_active=True`). | Accounts can be created with unverified email addresses. |
| **No audit logging table** | Security-sensitive actions are written to stdout logs only (no persistent audit trail). | Logs depend on external log retention/aggregation. |

## Secrets Hygiene

- `backend/.env` is listed in `.gitignore` and must never be committed.
- This documentation uses placeholders only and includes no real API keys, passwords, or signing secrets.
- Always generate a strong random `SECRET_KEY` per environment.
