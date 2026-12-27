from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.carts.service import CartService


def get_cart_service(
    session: AsyncSession = Depends(get_db),
) -> CartService:
    return CartService(session=session)
