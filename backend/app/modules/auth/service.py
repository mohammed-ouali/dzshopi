import logging

from datetime import datetime, timezone

from app.core.exceptions import InvalidTokenException, TokenExpiredException

from redis.asyncio import Redis

from app.core.exceptions import InvalidTokenException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.modules.auth.exceptions import InvalidCredentialsException
from app.modules.auth.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.modules.users.service import UserService

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        user_service: UserService,
        redis: Redis
    ) -> None:
        self.user_service = user_service
        self.redis = redis

    async def register(self, payload: RegisterRequest) -> TokenResponse:
        user = await self.user_service.create_user(payload)

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def login(self, payload: LoginRequest) -> TokenResponse:
        user = await self.user_service._get_by_email(payload.email)
        if (
            not user
            or not user.is_active
            or not verify_password(payload.password, user.password_hash)
        ):
            logger.warning("action=login email=%s reason=invalid_credentials", payload.email)
            raise InvalidCredentialsException()

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )


    async def refresh(self, payload: RefreshRequest) -> TokenResponse:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
    
        subject = decoded.get("sub")
        jti = decoded.get("jti")
        exp = decoded.get("exp")
    
        if not subject:
            logger.warning("action=refresh reason=missing_token_subject")
            raise InvalidTokenException("Token subject is missing.")
    
        if not isinstance(jti, str) or not jti:
            logger.warning("action=refresh reason=missing_token_jti")
            raise InvalidTokenException("Refresh token identifier is missing.")
    
        try:
            user_id = int(subject)
        except ValueError as exc:
            logger.warning("action=refresh reason=invalid_token_subject")
            raise InvalidTokenException("Invalid token subject.") from exc
    
        user = await self.user_service._get_by_id(user_id)
        if not user or not user.is_active:
            logger.warning(
                "action=refresh user_id=%s reason=user_not_found_or_inactive",
                user_id,
            )
            raise InvalidTokenException("User not found or inactive.")
    
        ttl = exp - int(datetime.now(timezone.utc).timestamp())
    
        if ttl <= 0:
            raise TokenExpiredException("Token has expired.")
    
        consumed = await self.redis.set(
            f"refresh:used:{jti}",
            "1",
            ex=ttl,
            nx=True,
        )
    
        if not consumed:
            logger.warning(
                "action=refresh user_id=%s reason=token_already_used",
                user_id,
            )
            raise InvalidTokenException("Refresh token has already been used.")
    
        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
    
        logger.info("action=refresh user_id=%s reason=token_rotated", user_id)
    
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def logout(self, access_token: str, refresh_token: str) -> None:
        access_payload = decode_token(
            access_token,
            expected_type="access",
        )
        refresh_payload = decode_token(
            refresh_token,
            expected_type="refresh",
        )
    
        now = int(datetime.now(timezone.utc).timestamp())
    
        access_ttl = access_payload["exp"] - now
        refresh_ttl = refresh_payload["exp"] - now
    
        if access_ttl <= 0 or refresh_ttl <= 0:
            raise TokenExpiredException("Token has expired.")
    
        access_jti = access_payload["jti"]
        refresh_jti = refresh_payload["jti"]
    
        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.set(
                f"access:revoked:{access_jti}",
                "1",
                ex=access_ttl,
            )
            pipe.set(
                f"refresh:used:{refresh_jti}",
                "1",
                ex=refresh_ttl,
            )
            await pipe.execute()