import logging
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orders.exceptions import (
    EmptyOrderItemsException,
    MissingCustomerInfoException,
    OrderCancellationNotAllowedException,
    OrderNotFoundException,
)
from app.modules.orders.models import Order, OrderItem
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import OrderCreate
from app.modules.products.exceptions import ProductVariantNotFoundException
from app.modules.users.models import User
from app.shared.enums import OrderStatus

logger = logging.getLogger(__name__)


class OrderService:
    def __init__(self, repository: OrderRepository, session: AsyncSession) -> None:
        self.repository = repository
        self.session = session

    async def get_all_orders(
        self,
        page: int = 1,
        limit: int = 10,
        user_id: int | None = None,
        status: OrderStatus | None = None,
        sort_by: str | None = "created_at",
        order: str = "desc",
    ) -> tuple[list[Order], int]:
        return await self.repository.get_all(
            page=page,
            limit=limit,
            user_id=user_id,
            status=status,
            sort_by=sort_by,
            order=order,
        )

    async def get_user_orders(
        self,
        user_id: int,
        actor: User,
        page: int = 1,
        limit: int = 10,
        status: OrderStatus | None = None,
        sort_by: str | None = "created_at",
        order: str = "desc",
    ) -> tuple[list[Order], int]:
        if not actor.is_admin and actor.id != user_id:
            logger.warning(
                "actor_id=%s target_user_id=%s reason=unauthorized_orders_list",
                actor.id,
                user_id,
            )
            raise OrderNotFoundException()
        return await self.get_all_orders(
            page=page,
            limit=limit,
            user_id=user_id,
            status=status,
            sort_by=sort_by,
            order=order,
        )

    async def get_order_by_id(
        self,
        order_id: int,
        include_items: bool = False,
        for_update: bool = False,
        actor: User | None = None,
    ) -> Order:
        order = await self.repository.get_by_id(
            order_id,
            include_items=include_items,
            for_update=for_update,
        )
        if order is None:
            logger.warning("order_id=%s reason=order_not_found", order_id)
            raise OrderNotFoundException()
        if actor is not None and not actor.is_admin and order.user_id != actor.id:
            logger.warning(
                "actor_id=%s order_id=%s reason=unauthorized_order_access",
                actor.id,
                order_id,
            )
            raise OrderNotFoundException()
        return order

    async def create_order(
        self,
        data: OrderCreate,
        user: User | None = None,
    ) -> Order:
        user_id = user.id if user is not None else None
        if user is not None:
            first_name = user.first_name
            last_name = user.last_name
        else:
            if not data.first_name or not data.last_name:
                logger.warning("reason=missing_guest_customer_info")
                raise MissingCustomerInfoException()
            first_name = data.first_name
            last_name = data.last_name

        if not data.items:
            logger.warning("user_id=%s reason=empty_order_items", user_id)
            raise EmptyOrderItemsException("An order must contain at least one item.")

        qty_by_variant: dict[int, int] = {}
        for item in data.items:
            qty_by_variant[item.product_variant_id] = (
                qty_by_variant.get(item.product_variant_id, 0) + item.quantity
            )

        try:
            variants = await self.repository.get_variants_for_update(list(qty_by_variant.keys()))
            variants_by_id = {v.id: v for v in variants}

            subtotal = Decimal("0.00")
            delivery_fee = Decimal("500.00")
            order_items: list[OrderItem] = []

            for variant_id, quantity in qty_by_variant.items():
                variant = variants_by_id.get(variant_id)
                if variant is None or not variant.is_active:
                    logger.warning(
                        "variant_id=%s reason=product_variant_not_found_or_inactive",
                        variant_id,
                    )
                    raise ProductVariantNotFoundException()

                unit_price = Decimal(str(variant.price))
                line_total = unit_price * quantity
                subtotal += line_total

                order_items.append(
                    OrderItem(
                        product_variant_id=variant.id,
                        product_name=variant.product.name,
                        variant_attributes=dict(variant.attributes or {}),
                        quantity=quantity,
                        unit_price=unit_price,
                        line_total=line_total,
                    )
                )

            total = subtotal + delivery_fee

            order = Order(
                user_id=user_id,
                first_name=first_name,
                last_name=last_name,
                customer_phone=data.customer_phone,
                wilaya=data.wilaya,
                delivery_desk=data.delivery_desk,
                status=OrderStatus.PENDING,
                payment_method="cash_on_delivery",
                subtotal=subtotal,
                delivery_fee=delivery_fee,
                total=total,
                items=order_items,
            )

            created = await self.repository.create(order)
            await self.session.commit()
            return created
        except Exception:
            await self.session.rollback()
            raise

    async def cancel_order(
        self,
        order_id: int,
        actor: User | None,
    ) -> Order:
        if actor is None:
            logger.warning("order_id=%s reason=guest_cancel_attempt", order_id)
            raise OrderCancellationNotAllowedException()
        try:
            order = await self.get_order_by_id(
                order_id,
                for_update=True,
                actor=actor,
            )
            order.status = OrderStatus.CANCELLED
            await self.repository.flush()
            await self.session.commit()
            return order
        except Exception:
            await self.session.rollback()
            raise

    async def update_status(
        self,
        order_id: int,
        status: OrderStatus,
        *,
        for_update: bool = False,
    ) -> Order:
        try:
            order = await self.get_order_by_id(order_id, for_update=for_update)
            order.status = status
            await self.repository.flush()
            await self.session.commit()
            await self.repository.refresh(order)
            return order
        except Exception:
            await self.session.rollback()
            raise
