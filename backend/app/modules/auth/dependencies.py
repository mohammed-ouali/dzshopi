from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from redis import Redis

from app.core.exceptions import AdminRequiredException, InvalidTokenException
from app.core.security import decode_token
from app.core.redis import redis_client
from app.core.email import EmailService
from app.modules.auth.service import AuthService
from app.modules.users.dependencies import get_user_service
from app.modules.users.models import User
from app.modules.users.service import UserService

bearer_scheme = HTTPBearer(auto_error=False)

def get_redis() -> Redis:
    return redis_client

def get_email_service() -> EmailService:
    return EmailService()


def get_auth_service(
    user_service: UserService = Depends(get_user_service),
    email_service: EmailService = Depends(get_email_service),
    redis: Redis = Depends(get_redis)
) -> AuthService:
    return AuthService(
        user_service=user_service,
        email_service=email_service,
        redis=redis
    )


async def _resolve_user_from_token(
    token: str,
    user_service: UserService,
) -> User:
    payload = decode_token(token, expected_type="access")

    jti = payload["jti"]

    if await redis_client.exists(f"access:revoked:{jti}"):
        raise InvalidTokenException("Access token has been revoked.")
    
    subject = payload.get("sub")
    if not subject:
        raise InvalidTokenException("Token subject is missing.")

    try:
        user_id = int(subject)
    except ValueError as exc:
        raise InvalidTokenException("Invalid token subject.") from exc

    user = await user_service._get_by_id(user_id)
    if not user or not user.is_active:
        raise InvalidTokenException("User not found or inactive.")

    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user_service: UserService = Depends(get_user_service),
) -> User:
    if credentials is None or not credentials.credentials:
        raise InvalidTokenException("Authentication credentials were not provided.")

    return await _resolve_user_from_token(credentials.credentials, user_service)


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user_service: UserService = Depends(get_user_service),
) -> User | None:
    if credentials is None or not credentials.credentials:
        return None

    return await _resolve_user_from_token(credentials.credentials, user_service)


async def get_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_admin:
        raise AdminRequiredException()
    return current_user
