from app.core.exceptions import InvalidTokenException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.modules.auth.exceptions import InvalidCredentials
from app.modules.auth.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserResponse
from app.modules.users.service import UserService


class AuthService:
    def __init__(
        self,
        user_repository: UserRepository,
        user_service: UserService,
    ) -> None:
        self.user_repository = user_repository
        self.user_service = user_service

    async def register(self, payload: RegisterRequest) -> UserResponse:
        return await self.user_service.create_user(payload)

    async def login(self, payload: LoginRequest) -> TokenResponse:
        user = await self.user_repository.get_by_email(payload.email)
        if (
            not user
            or not user.is_active
            or not verify_password(payload.password, user.password_hash)
        ):
            raise InvalidCredentials()

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def refresh(self, payload: RefreshRequest) -> TokenResponse:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
        subject = decoded.get("sub")
        if not subject:
            raise InvalidTokenException("Token subject is missing.")

        try:
            user_id = int(subject)
        except ValueError as exc:
            raise InvalidTokenException("Invalid token subject.") from exc

        user = await self.user_repository.get_by_id(user_id)
        if not user or not user.is_active:
            raise InvalidTokenException("User not found or inactive.")

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )
