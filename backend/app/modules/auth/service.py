import logging

from datetime import datetime, timezone

from app.core.exceptions import InvalidTokenException, TokenExpiredException

from redis.asyncio import Redis

from app.core.exceptions import InvalidTokenException
from app.core.config import settings
from app.core.email import EmailService
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
    generate_password_reset_token,
    hash_password_reset_token
)
from app.modules.auth.exceptions import InvalidCredentialsException
from app.modules.auth.schemas import LoginRequest, RefreshRequest, RegisterRequest,ForgotPasswordRequest, ResetPasswordRequest, TokenResponse
from app.modules.users.service import UserService

logger = logging.getLogger(__name__)

PASSWORD_RESET_TTL = 900

PASSWORD_RESET_USER_KEY = "password_reset:user:{}"
PASSWORD_RESET_TOKEN_KEY = "password_reset:token:{}"


class AuthService:
    def __init__(
        self,
        user_service: UserService,
        email_service: EmailService,
        redis: Redis
    ) -> None:
        self.user_service = user_service
        self.email_service = email_service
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

    async def forgot_password(
        self,
        payload: ForgotPasswordRequest,
    ) -> dict[str, str] | None:
        user = await self.user_service._get_by_email(payload.email)
    
        if not user or not user.is_active:
            logger.info("action=forgot_password reason=request_processed")
            return None
    
        token = generate_password_reset_token()
        token_hash = hash_password_reset_token(token)
    
        user_key = PASSWORD_RESET_USER_KEY.format(user.id)
        token_key = PASSWORD_RESET_TOKEN_KEY.format(token_hash)
    
        script = """
            local old_hash = redis.call("GET", KEYS[1])
    
            if old_hash then
                redis.call("DEL", ARGV[1] .. old_hash)
            end
    
            redis.call(
                "SET",
                KEYS[1],
                ARGV[2],
                "EX",
                ARGV[3]
            )
    
            redis.call(
                "SET",
                ARGV[1] .. ARGV[2],
                ARGV[4],
                "EX",
                ARGV[3]
            )
    
            return 1
        """
    
        await self.redis.eval(
            script,
            1,
            user_key,
            PASSWORD_RESET_TOKEN_KEY.format(""),
            token_hash,
            PASSWORD_RESET_TTL,
            str(user.id),
        )
    
        reset_url = (
            f"{settings.frontend_url.rstrip('/')}"
            f"/reset-password?token={token}"
        )
    
        logger.info(
            "action=forgot_password user_id=%s reason=reset_token_created",
            user.id,
        )
    
        return {
            "to_email": user.email,
            "reset_url": reset_url,
        }

    async def reset_password(
        self,
        payload: ResetPasswordRequest,
    ) -> None:
        token_hash = hash_password_reset_token(payload.token)
    
        token_key = PASSWORD_RESET_TOKEN_KEY.format(token_hash)
    
        script = """
            local user_id = redis.call("GET", KEYS[1])
    
            if not user_id then
                return nil
            end
    
            local user_key = ARGV[1] .. user_id
            local current_hash = redis.call("GET", user_key)
    
            if current_hash ~= ARGV[2] then
                return nil
            end
    
            redis.call("DEL", KEYS[1])
            redis.call("DEL", user_key)
    
            return user_id
        """
    
        user_id = await self.redis.eval(
            script,
            1,
            token_key,
            PASSWORD_RESET_USER_KEY.format(""),
            token_hash,
        )
    
        if not user_id:
            logger.warning(
                "action=reset_password reason=invalid_or_expired_token"
            )
            raise InvalidTokenException(
                "Invalid or expired password reset token."
            )
    
        await self.user_service.update_password(
            user_id=int(user_id),
            new_password=payload.new_password,
        )
    
        logger.info(
            "action=reset_password user_id=%s reason=password_reset",
            user_id,
        )