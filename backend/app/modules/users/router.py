from fastapi import APIRouter, Depends, Path, Query, status
from fastapi.responses import Response

from app.core.exception_handlers import ProblemDetails
from app.modules.auth.dependencies import get_admin, get_current_user
from app.modules.users.dependencies import get_user_service
from app.modules.users.models import User
from app.modules.users.schemas import ChangePasswordRequest, UserResponse, UserUpdate
from app.modules.users.service import UserService
from app.shared.pagination import PaginatedResponse

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


# Current user profile


@router.get(
    "/profile",
    summary="Get current user profile",
    description="Retrieve the authenticated user's own profile.",
    response_model=UserResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return await service.get_user_by_id(current_user.id)


@router.patch(
    "/profile",
    summary="Update current user profile",
    description="Partially update the authenticated user's own profile.",
    response_model=UserResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def update_my_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return await service.update_user(current_user.id, payload)


@router.patch(
    "/me/password",
    summary="Change current user password",
    description="Change the authenticated user's password after verifying the current password.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> Response:
    await user_service.change_password(
        user_id=current_user.id,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/profile/deactivate",
    summary="Deactivate current user profile",
    description="Deactivate the authenticated user's own account.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def deactivate_my_profile(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    await service.deactivate(current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Admin / User management


@router.get(
    "",
    summary="List users",
    description="Retrieve a paginated list of users with optional filtering and sorting.",
    response_model=PaginatedResponse[UserResponse],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_users(
    page: int = Query(
        default=1,
        ge=1,
        description="Page number, starting from 1.",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of users to return per page.",
    ),
    q: str | None = Query(
        default=None,
        description="Search users by first name, last name, or email.",
    ),
    sort_by: str | None = Query(
        default=None,
        description="Field to sort by (id, first_name, last_name, email, is_active).",
    ),
    order: str | None = Query(
        default=None,
        description="Sort direction (asc or desc).",
    ),
    is_active: bool | None = Query(
        default=True,
        description="Filter users by active status.",
    ),
    _admin: User = Depends(get_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.get_all_users(
        page=page,
        limit=limit,
        q=q,
        sort_by=sort_by,
        order=order,
        is_active=is_active,
    )


@router.get(
    "/{user_id}",
    summary="Get user",
    description="Retrieve a user by ID (admin only).",
    response_model=UserResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_user(
    user_id: int = Path(
        description="ID of the user to retrieve.",
    ),
    _admin: User = Depends(get_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.get_user_by_id(user_id)


@router.post(
    "/{user_id}/deactivate",
    summary="Deactivate user",
    description="Deactivate an existing user account (admin only).",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def deactivate_user(
    user_id: int = Path(
        description="ID of the user to deactivate.",
    ),
    _admin: User = Depends(get_admin),
    service: UserService = Depends(get_user_service),
):
    await service.deactivate(user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{user_id}/activate",
    summary="Activate user",
    description="Activate an existing user account (admin only).",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def activate_user(
    user_id: int = Path(
        description="ID of the user to activate.",
    ),
    _admin: User = Depends(get_admin),
    service: UserService = Depends(get_user_service),
):
    await service.activate(user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
