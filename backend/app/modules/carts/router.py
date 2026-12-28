from fastapi import APIRouter, Depends, Path, status
from fastapi.responses import Response

from app.core.exception_handlers import ProblemDetails
from app.modules.auth.dependencies import get_current_user
from app.modules.carts.dependencies import get_cart_service
from app.modules.carts.schemas import (
    CartItemAdd,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
)
from app.modules.carts.service import CartService
from app.modules.users.models import User

router = APIRouter(
    prefix="/carts",
    tags=["Carts"],
)


# Current User Cart


@router.get(
    "/me",
    summary="Get my cart",
    description="Retrieve the authenticated user's cart.",
    response_model=CartResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_my_cart(
    current_user: User = Depends(get_current_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.get_cart(current_user.id)


# Cart Items


@router.post(
    "/me/items",
    summary="Add item to cart",
    description=(
        "Add a product variant item to the authenticated user's cart, "
        "or increment its quantity if already present."
    ),
    response_model=CartItemResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def add_cart_item(
    payload: CartItemAdd,
    current_user: User = Depends(get_current_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.add_item(current_user.id, payload)


@router.patch(
    "/me/items/{item_id}",
    summary="Update cart item quantity",
    description="Update the quantity of an item in the authenticated user's cart.",
    response_model=CartItemResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def update_cart_item(
    item_id: int = Path(
        description="ID of the cart item to update.",
    ),
    payload: CartItemUpdate = ...,
    current_user: User = Depends(get_current_user),
    service: CartService = Depends(get_cart_service),
):
    return await service.update_item(current_user.id, item_id, payload)


@router.delete(
    "/me/items/{item_id}",
    summary="Remove item from cart",
    description="Remove a specific item from the authenticated user's cart.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def remove_cart_item(
    item_id: int = Path(
        description="ID of the cart item to remove.",
    ),
    current_user: User = Depends(get_current_user),
    service: CartService = Depends(get_cart_service),
):
    await service.remove_item(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/me/items",
    summary="Clear cart",
    description="Remove all items from the authenticated user's cart.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def clear_cart(
    current_user: User = Depends(get_current_user),
    service: CartService = Depends(get_cart_service),
):
    await service.clear_cart(current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
