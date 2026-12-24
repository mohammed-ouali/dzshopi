from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService


def get_order_repository(
    db: AsyncSession = Depends(get_db),
) -> OrderRepository:
    return OrderRepository(db)


def get_order_service(
    order_repo: OrderRepository = Depends(get_order_repository),
    db: AsyncSession = Depends(get_db),
) -> OrderService:
    return OrderService(
        repository=order_repo,
        session=db,
    )
