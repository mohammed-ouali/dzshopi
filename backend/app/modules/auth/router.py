from fastapi import APIRouter, Depends, status, Response, BackgroundTasks
from fastapi.security import HTTPAuthorizationCredentials

from app.core.exception_handlers import ProblemDetails
from app.modules.auth.dependencies import get_auth_service, get_current_user, bearer_scheme
from app.modules.auth.schemas import LoginRequest, RefreshRequest, RegisterRequest, LogoutRequest, ForgotPasswordRequest, ResetPasswordRequest, TokenResponse
from app.modules.auth.service import AuthService
from app.modules.users.models import User

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


@router.post(
    "/register",
    summary="Register user",
    description="Create a new user account.",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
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
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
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
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout(
    payload: LogoutRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> Response:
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
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def reset_password(
    payload: ResetPasswordRequest,
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.reset_password(payload)

    return Response(status_code=status.HTTP_204_NO_CONTENT)