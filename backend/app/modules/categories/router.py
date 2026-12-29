from fastapi import APIRouter, Depends, Path, status
from fastapi.responses import Response

from app.core.exception_handlers import ProblemDetails
from app.modules.auth.dependencies import get_admin, get_optional_user
from app.modules.categories.dependencies import get_category_service
from app.modules.categories.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.modules.categories.service import CategoryService
from app.modules.users.models import User

router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
)


@router.get(
    "",
    summary="List categories",
    description="Retrieve active categories. Admins retrieve both active and inactive categories.",
    response_model=list[CategoryResponse],
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_categories(
    _current_user: User | None = Depends(get_optional_user),
    service: CategoryService = Depends(get_category_service),
):
    is_active = True

    if _current_user is not None and _current_user.is_admin:
        is_active = None

    return await service.get_all(is_active=is_active)


@router.get(
    "/{category_id}",
    summary="Get category",
    description=(
        "Retrieve an active category by ID.Admins can retrieve both active and inactive categories."
    ),
    response_model=CategoryResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_category(
    category_id: int = Path(
        description="ID of the category to retrieve.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CategoryService = Depends(get_category_service),
):
    is_admin = _current_user is not None and _current_user.is_admin
    return await service.get_by_id(category_id, is_admin=is_admin)


@router.post(
    "",
    summary="Create category",
    description="Create a new category.",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def create_category(
    payload: CategoryCreate,
    _admin: User = Depends(get_admin),
    service: CategoryService = Depends(get_category_service),
):
    return await service.create(payload)


@router.patch(
    "/{category_id}",
    summary="Update category",
    description="Partially update an existing category.",
    response_model=CategoryResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def update_category(
    category_id: int = Path(
        description="ID of the category to update.",
    ),
    payload: CategoryUpdate = ...,
    _admin: User = Depends(get_admin),
    service: CategoryService = Depends(get_category_service),
):
    return await service.update(category_id, payload)


@router.post(
    "/{category_id}/deactivate",
    summary="Deactivate category",
    description="Deactivate an existing category and its associated products and variants.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def deactivate_category(
    category_id: int = Path(
        description="ID of the category to deactivate.",
    ),
    _admin: User = Depends(get_admin),
    service: CategoryService = Depends(get_category_service),
):
    await service.deactivate(category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{category_id}/activate",
    summary="Activate category",
    description="Activate an existing category.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def activate_category(
    category_id: int = Path(
        description="ID of the category to activate.",
    ),
    _admin: User = Depends(get_admin),
    service: CategoryService = Depends(get_category_service),
):
    await service.activate(category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
