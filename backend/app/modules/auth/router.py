from fastapi import APIRouter, BackgroundTasks, Depends, Response, status
from fastapi.security import HTTPAuthorizationCredentials

from app.core.exception_handlers import ProblemDetails
from app.core.exceptions import InvalidTokenException
from app.core.rate_limiter import create_rate_limiter
from app.modules.auth.dependencies import bearer_scheme, get_auth_service, get_current_user
from app.modules.auth.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.modules.auth.service import AuthService
from app.modules.users.models import User

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


register_limiter = create_rate_limiter(
    limit=5,
    window=60,
    identifier="register",
)

login_limiter = create_rate_limiter(
    limit=5,
    window=60,
    identifier="login",
)

forgot_password_limiter = create_rate_limiter(
    limit=3,
    window=60,
    identifier="forgot_password",
)

reset_password_limiter = create_rate_limiter(
    limit=5,
    window=60,
    identifier="reset_password",
)


@router.post(
    "/register",
    summary="Register user",
    description="Create a new user account.",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(register_limiter)],
    responses={
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ProblemDetails},
    },
)
async def register(
    payload: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
):
    return await service.register(payload)


@router.post(
    "/login",
    summary="Login",
    description="Authenticate with email and password and receive access and refresh tokens.",
    response_model=TokenResponse,
    dependencies=[Depends(login_limiter)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ProblemDetails},
    },
)
async def login(
    payload: LoginRequest,
    service: AuthService = Depends(get_auth_service),
):
    return await service.login(payload)


@router.post(
    "/refresh",
    summary="Refresh token",
    description="Exchange a valid refresh token for a new access and refresh token pair.",
    response_model=TokenResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def refresh(
    payload: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
):
    return await service.refresh(payload)


@router.post(
    "/logout",
    summary="Logout",
    description="Revoke the current access token and invalidate the provided refresh token.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def logout(
    payload: LogoutRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> Response:
    if credentials is None or not credentials.credentials:
        raise InvalidTokenException("Authentication credentials were not provided.")
    await auth_service.logout(
        access_token=credentials.credentials,
        refresh_token=payload.refresh_token,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/forgot-password",
    summary="Request password reset",
    description="Send a password reset link if the email belongs to an active account.",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(forgot_password_limiter)],
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ProblemDetails},
    },
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    service: AuthService = Depends(get_auth_service),
):
    email_data = await service.forgot_password(payload)

    if email_data:
        background_tasks.add_task(
            service.email_service.send_password_reset_email,
            **email_data,
        )

    return {
        "message": "If the email is associated with an account, a password reset link will be sent."
    }


@router.post(
    "/reset-password",
    summary="Reset password",
    description="Reset the account password using a valid reset token.",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(reset_password_limiter)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ProblemDetails},
    },
)
async def reset_password(
    payload: ResetPasswordRequest,
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.reset_password(payload)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
