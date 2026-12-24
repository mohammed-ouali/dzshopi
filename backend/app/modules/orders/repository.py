from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.orders.models import Order
from app.modules.products.models import ProductVariant
from app.shared.enums import OrderStatus


class OrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all(
        self,
        page: int = 1,
        limit: int = 10,
        user_id: int | None = None,
        status: OrderStatus | None = None,
        sort_by: str | None = "created_at",
        order: str = "desc",
    ) -> tuple[list[Order], int]:

        query = select(Order)
        count_query = select(func.count()).select_from(Order)

        if user_id is not None:
            query = query.where(Order.user_id == user_id)
            count_query = count_query.where(Order.user_id == user_id)

        if status is not None:
            query = query.where(Order.status == status)
            count_query = count_query.where(Order.status == status)

        sort_columns = {
            "id": Order.id,
            "created_at": Order.created_at,
            "status": Order.status,
        }
        sort_column = sort_columns.get(sort_by, Order.created_at)
        query = query.order_by(sort_column.asc() if order == "asc" else sort_column.desc())

        offset = (page - 1) * limit
        orders = list(
            (await self.session.execute(query.offset(offset).limit(limit))).scalars().all()
        )
        total = (await self.session.execute(count_query)).scalar_one()
        return orders, total

    async def get_by_id(
        self,
        order_id: int,
        include_items: bool = False,
        for_update: bool = False,
    ) -> Order | None:
        stmt = select(Order).where(Order.id == order_id)
        if include_items:
            stmt = stmt.options(selectinload(Order.items))
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_variants_for_update(
        self,
        variant_ids: list[int],
    ) -> list[ProductVariant]:
        ordered_ids = sorted(set(variant_ids))
        if not ordered_ids:
            return []

        stmt = (
            select(ProductVariant)
            .options(selectinload(ProductVariant.product))
            .where(ProductVariant.id.in_(ordered_ids))
            .order_by(ProductVariant.id.asc())
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, order: Order) -> Order:
        self.session.add(order)
        await self.session.flush()
        await self.session.refresh(order)
        return order

    async def flush(self) -> None:
        await self.session.flush()

    async def update(self, order: Order, status: str) -> Order:
        order.status = status
        await self.session.flush()
        await self.session.refresh(order)
        return order
