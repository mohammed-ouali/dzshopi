from fastapi import APIRouter, Depends, Path, Query, status
from fastapi.responses import Response

from app.core.exception_handlers import ProblemDetails
from app.modules.auth.dependencies import get_optional_user
from app.modules.carts.dependencies import get_cart_service
from app.modules.carts.schemas import (
    CartCreate,
    CartItemCreate,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
    CartUpdate,
)
from app.modules.carts.service import CartService
from app.modules.users.models import User
from app.shared.pagination import PaginatedResponse

router = APIRouter(
    prefix="/carts",
    tags=["Carts"],
)


# Carts


@router.get(
    "",
    summary="List carts",
    description="Retrieve a paginated list of carts.",
    response_model=PaginatedResponse[CartResponse],
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_carts(
    page: int = Query(
        default=1,
        ge=1,
        description="Page number, starting from 1.",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of carts to return per page.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    items, total = await service.get_all(page=page, limit=limit)
    return PaginatedResponse[CartResponse](
        items=items,
        total=total,
        page=page,
        limit=limit,
    )


@router.get(
    "/user/{user_id}",
    summary="Get cart by user",
    description="Retrieve a cart by user ID, including its items.",
    response_model=CartResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_cart_by_user(
    user_id: int = Path(
        description="ID of the user whose cart to retrieve.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.get_by_user_id(user_id)


@router.get(
    "/{cart_id}",
    summary="Get cart",
    description="Retrieve a cart by ID, including its items.",
    response_model=CartResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_cart(
    cart_id: int = Path(
        description="ID of the cart to retrieve.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.get_by_id(cart_id)


@router.post(
    "",
    summary="Create cart",
    description="Create a new cart for a user.",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def create_cart(
    payload: CartCreate,
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.create(payload)


@router.patch(
    "/{cart_id}",
    summary="Update cart",
    description="Partially update an existing cart.",
    response_model=CartResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def update_cart(
    cart_id: int = Path(
        description="ID of the cart to update.",
    ),
    payload: CartUpdate = ...,
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.update(cart_id, payload)


@router.delete(
    "/{cart_id}",
    summary="Delete cart",
    description="Delete an existing cart.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def delete_cart(
    cart_id: int = Path(
        description="ID of the cart to delete.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    await service.delete(cart_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Cart Items


@router.get(
    "/{cart_id}/items",
    summary="List cart items",
    description="Retrieve a paginated list of items in a cart.",
    response_model=PaginatedResponse[CartItemResponse],
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_cart_items(
    cart_id: int = Path(
        description="ID of the cart whose items are being retrieved.",
    ),
    page: int = Query(
        default=1,
        ge=1,
        description="Page number, starting from 1.",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of cart items to return per page.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    items, total = await service.get_items(
        cart_id=cart_id,
        page=page,
        limit=limit,
    )
    return PaginatedResponse[CartItemResponse](
        items=items,
        total=total,
        page=page,
        limit=limit,
    )


@router.get(
    "/{cart_id}/items/{item_id}",
    summary="Get cart item",
    description="Retrieve a cart item.",
    response_model=CartItemResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_cart_item(
    cart_id: int = Path(
        description="ID of the cart.",
    ),
    item_id: int = Path(
        description="ID of the cart item to retrieve.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.get_item_by_id(cart_id, item_id)


@router.post(
    "/{cart_id}/items",
    summary="Create cart item",
    description="Add a product variant item to a cart.",
    response_model=CartItemResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def create_cart_item(
    cart_id: int = Path(
        description="ID of the cart.",
    ),
    payload: CartItemCreate = ...,
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.create_item(cart_id, payload)


@router.patch(
    "/{cart_id}/items/{item_id}",
    summary="Update cart item",
    description="Partially update a cart item.",
    response_model=CartItemResponse,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def update_cart_item(
    cart_id: int = Path(
        description="ID of the cart.",
    ),
    item_id: int = Path(
        description="ID of the cart item to update.",
    ),
    payload: CartItemUpdate = ...,
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.update_item(cart_id, item_id, payload)


@router.delete(
    "/{cart_id}/items/{item_id}",
    summary="Delete cart item",
    description="Remove an item from a cart.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def delete_cart_item(
    cart_id: int = Path(
        description="ID of the cart.",
    ),
    item_id: int = Path(
        description="ID of the cart item to delete.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    await service.delete_item(cart_id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/{cart_id}/items",
    summary="Clear cart",
    description="Remove all items from a cart.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def clear_cart(
    cart_id: int = Path(
        description="ID of the cart to clear.",
    ),
    _current_user: User | None = Depends(get_optional_user),
    service: CartService = Depends(get_cart_service),
):
    await service.clear_cart(cart_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
