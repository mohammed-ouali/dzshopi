from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.orders.service import OrderService


def get_order_service(
    session: AsyncSession = Depends(get_db),
) -> OrderService:
    return OrderService(session)
