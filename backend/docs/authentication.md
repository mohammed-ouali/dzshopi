# Authentication and Authorization

Authentication is implemented in `app/modules/auth/` and `app/core/security.py`, combining stateless **JWT** access/refresh tokens (`PyJWT`), **Argon2** password hashing (`pwdlib[argon2]`), and **Redis** state for refresh rotation, logout revocation, and password resets.

## Password Hashing

`app/core/security.py` configures `PasswordHash((Argon2Hasher(),))` via `pwdlib`:

- `get_password_hash(password)` hashes plaintext passwords with Argon2.
- `verify_password(plain_password, hashed_password)` verifies credentials during login and password change.

Passwords must be 8–128 characters on registration (`UserCreate`), password reset (`ResetPasswordRequest`), and password change (`ChangePasswordRequest`). Login accepts 1–128 characters (`LoginRequest`).

## JWT Structure and Lifecycle

Tokens are signed with `settings.secret_key` using `settings.algorithm` (configured as `HS256` in `.env.example` and `compose.yml`).

| Claim | Access Token | Refresh Token |
|---|---|---|
| `sub` | `str(user.id)` | `str(user.id)` |
| `type` | `"access"` | `"refresh"` |
| `jti` | `secrets.token_urlsafe(32)` | `secrets.token_urlsafe(32)` |
| `iat` | Issued-at UTC epoch (int) | Issued-at UTC epoch (int) |
| `exp` | `iat + access_token_expire_minutes` (30m default in `.env.example`) | `iat + refresh_token_expire_days` (7d default in `.env.example`) |

`decode_token(token, expected_type)` verifies the signature, expiration (`TokenExpiredException` -> `401`), expected `type` claim, and presence of a non-empty string `jti` (`InvalidTokenException` -> `401`).

## Auth Flows

### 1. Registration (`POST /api/auth/register`)

- Rate limit: `5` requests per `60` seconds per IP (`identifier="register"`).
- Delegates to `UserService.create_user`, which checks email uniqueness (case-sensitive, `409 Conflict` if exists), hashes the password with Argon2, creates the `User` (`is_active=True`, `is_admin=False`) and an empty `Cart` in one transaction.
- Returns `TokenResponse` (`access_token`, `refresh_token`, `token_type="bearer"`) with HTTP `201`.

### 2. Login (`POST /api/auth/login`)

- Rate limit: `5` requests per `60` seconds per IP (`identifier="login"`).
- Looks up the user by email. If the user does not exist, `is_active` is `False`, or the password does not verify, raises `InvalidCredentialsException` (`401`).
- Returns `TokenResponse` with HTTP `200`.

### 3. Refresh Token Rotation (`POST /api/auth/refresh`)

- Decodes the refresh token with `expected_type="refresh"`.
- Verifies `sub`, `jti`, and that the user exists and is active.
- Computes remaining TTL (`exp - now`); raises `401` if expired.
- Marks the refresh token as consumed in Redis atomically using `SET refresh:used:{jti} "1" EX <ttl> NX`.
  - If the key already existed (`consumed` is falsy), raises `InvalidTokenException("Refresh token has already been used.")` (`401`).
- Issues and returns a fresh access/refresh token pair.

### 4. Logout (`POST /api/auth/logout`)

- Requires a valid Bearer access token (`get_current_user`) and a `refresh_token` in the request body (`LogoutRequest`).
- Decodes both tokens, verifies remaining TTL > 0 on both, and executes a Redis transaction (`pipeline(transaction=True)`) to set:
  - `access:revoked:{access_jti} = "1"` with TTL `access_ttl`
  - `refresh:used:{refresh_jti} = "1"` with TTL `refresh_ttl`
- Returns HTTP `204 No Content`.

### 5. Forgot Password (`POST /api/auth/forgot-password`)

- Rate limit: `3` requests per `60` seconds per IP (`identifier="forgot_password"`).
- Always returns HTTP `202 Accepted` with the same generic message to avoid revealing whether an email exists.
- If an active user matches the email:
  1. Generates a random token (`secrets.token_urlsafe(32)`) and hashes it with SHA-256.
  2. Executes a Redis Lua script that deletes any previous reset token for that user and stores:
     - `password_reset:user:{user_id}` -> `<token_hash>` (TTL `900` seconds / 15 min)
     - `password_reset:token:{token_hash}` -> `<user_id>` (TTL `900` seconds / 15 min)
  3. Builds `{FRONTEND_URL}/reset-password?token={token}` and schedules `EmailService.send_password_reset_email` via FastAPI `BackgroundTasks`.

### 6. Reset Password (`POST /api/auth/reset-password`)

- Rate limit: `5` requests per `60` seconds per IP (`identifier="reset_password"`).
- SHA-256 hashes the submitted token and executes a Redis Lua script that:
  1. Reads `user_id` from `password_reset:token:{token_hash}`.
  2. Verifies `password_reset:user:{user_id}` still equals `token_hash`.
  3. Atomically deletes both keys and returns `user_id`.
- If missing or mismatched, raises `InvalidTokenException` (`401`).
- Updates the user's password via `UserService.update_password` and returns HTTP `204 No Content`.

## Authorization Dependencies

Defined in `app/modules/auth/dependencies.py` using `HTTPBearer(auto_error=False)`:

| Dependency | Missing Header | Invalid / Expired / Revoked Token | Non-Admin User |
|---|---|---|---|
| `get_optional_user` | Returns `None` (guest) | Raises `401` | Returns `User` |
| `get_current_user` | Raises `401` | Raises `401` | Returns `User` |
| `get_admin` | Raises `401` | Raises `401` | Raises `403 Forbidden` |

`_resolve_user_from_token` checks `await redis_client.exists(f"access:revoked:{jti}")` and ensures the user still exists and has `is_active=True`.

## Account Protection and Known Limitations

- **Password change/reset does not revoke active tokens**: Neither `UserService.change_password` nor `AuthService.reset_password` invalidates existing access or refresh tokens.
- **No refresh token family tracking**: Reusing a rotated refresh token is rejected (`401`), but it does not revoke the newer token pair issued from that chain.
- **No account lockout**: Brute-force protection relies solely on per-IP Redis rate limits (`5/60s` on login).
- **Direct Redis client reference**: `_resolve_user_from_token` reads the module-level `redis_client` directly instead of using `Depends(get_redis)`.
- **Fail-closed revocation check**: If Redis is unreachable, `access:revoked:{jti}` raises an unhandled error (`500`) rather than bypassing revocation.
- **No email verification flow**: Newly registered accounts are immediately `is_active=True`.
- **Resend sender address**: `EmailService` uses the hardcoded sender `DzShopi <onboarding@resend.dev>`.
