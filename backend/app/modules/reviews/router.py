from fastapi import APIRouter, Depends, Path, Query, status
from fastapi.responses import Response

from app.core.exception_handlers import ProblemDetails
from app.modules.auth.dependencies import (
    get_admin,
    get_current_user,
    get_optional_user,
)
from app.modules.reviews.dependencies import get_review_service
from app.modules.reviews.schemas import (
    ReviewCreate,
    ReviewResponse,
    ReviewUpdate,
)
from app.modules.reviews.service import ReviewService
from app.modules.users.models import User

router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
)


@router.get(
    "",
    summary="List reviews",
    description=(
        "Retrieve all reviews, including inactive reviews, with optional filtering (admin only)."
    ),
    response_model=list[ReviewResponse],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_reviews(
    is_active: bool | None = Query(
        default=None,
        description="Filter reviews by active status.",
    ),
    product_id: int | None = Query(
        default=None,
        description="Filter reviews by product ID.",
    ),
    user_id: int | None = Query(
        default=None,
        description="Filter reviews by user ID.",
    ),
    rating: int | None = Query(
        default=None,
        ge=1,
        le=5,
        description="Filter reviews by rating (1 to 5).",
    ),
    _admin: User = Depends(get_admin),
    service: ReviewService = Depends(get_review_service),
):
    return await service.get_all(
        is_active=is_active,
        product_id=product_id,
        user_id=user_id,
        rating=rating,
    )


@router.get(
    "/product/{product_id}",
    summary="List product reviews",
    description=(
        "Retrieve active reviews for a product. "
        "Admins can retrieve all reviews including inactive ones."
    ),
    response_model=list[ReviewResponse],
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_product_reviews(
    product_id: int = Path(
        description="ID of the product whose reviews to retrieve.",
    ),
    is_active: bool | None = Query(
        default=None,
        description="Filter reviews by active status (admin only).",
    ),
    current_user: User | None = Depends(get_optional_user),
    service: ReviewService = Depends(get_review_service),
):
    effective_is_active: bool | None = True
    if current_user is not None and current_user.is_admin:
        effective_is_active = is_active

    return await service.get_product_reviews(
        product_id=product_id,
        is_active=effective_is_active,
    )


@router.get(
    "/user/{user_id}",
    summary="List user reviews",
    description="Retrieve all reviews belonging to a specific user (admin only).",
    response_model=list[ReviewResponse],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_user_reviews(
    user_id: int = Path(
        description="ID of the user whose reviews to retrieve.",
    ),
    is_active: bool | None = Query(
        default=None,
        description="Filter reviews by active status.",
    ),
    _admin: User = Depends(get_admin),
    service: ReviewService = Depends(get_review_service),
):
    return await service.get_user_reviews(
        user_id=user_id,
        is_active=is_active,
    )


@router.get(
    "/{review_id}",
    summary="Get review",
    description=(
        "Retrieve a review by ID. Regular users and guests can only retrieve "
        "active reviews; admins can retrieve both active and inactive reviews."
    ),
    response_model=ReviewResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_review(
    review_id: int = Path(
        description="ID of the review to retrieve.",
    ),
    current_user: User | None = Depends(get_optional_user),
    service: ReviewService = Depends(get_review_service),
):
    is_admin = current_user is not None and current_user.is_admin
    return await service.get_by_id(review_id, is_admin=is_admin)


@router.post(
    "",
    summary="Create review",
    description=(
        "Create a new review for a product. "
        "Requires the authenticated user to have ordered the product before."
    ),
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def create_review(
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
):
    return await service.create(current_user.id, payload)


@router.patch(
    "/{review_id}",
    summary="Update review",
    description=(
        "Partially update your own review. "
        "Only the review owner may update review content; "
        "admins cannot modify a user's review content."
    ),
    response_model=ReviewResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def update_review(
    review_id: int = Path(
        description="ID of the review to update.",
    ),
    payload: ReviewUpdate = ...,
    current_user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
):
    return await service.update(review_id, current_user, payload)


@router.post(
    "/{review_id}/deactivate",
    summary="Deactivate review",
    description=(
        "Deactivate a review."
        "Users can deactivate their own review;"
        "admins can deactivate any review."
    ),
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def deactivate_review(
    review_id: int = Path(
        description="ID of the review to deactivate.",
    ),
    current_user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
):
    await service.deactivate(review_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{review_id}/activate",
    summary="Activate review",
    description="Activate an inactive review (admin only).",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def activate_review(
    review_id: int = Path(
        description="ID of the review to activate.",
    ),
    _admin: User = Depends(get_admin),
    service: ReviewService = Depends(get_review_service),
):
    await service.activate(review_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
