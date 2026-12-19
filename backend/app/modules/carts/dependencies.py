from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.carts.repository import CartItemRepository, CartRepository
from app.modules.carts.service import CartService


def get_cart_repository(
    db: AsyncSession = Depends(get_db),
) -> CartRepository:
    return CartRepository(db)


def get_cart_item_repository(
    db: AsyncSession = Depends(get_db),
) -> CartItemRepository:
    return CartItemRepository(db)


def get_cart_service(
    cart_repo: CartRepository = Depends(get_cart_repository),
    item_repo: CartItemRepository = Depends(get_cart_item_repository),
) -> CartService:
    return CartService(
        repository=cart_repo,
        item_repository=item_repo,
    )
