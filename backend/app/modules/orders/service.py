import logging
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.modules.carts.models import Cart, CartItem
from app.modules.orders.exceptions import (
    EmptyOrderItemsException,
    InvalidOrderStatusTransitionException,
    MissingCustomerInfoException,
    OrderCancellationNotAllowedException,
    OrderNotFoundException,
    StockInsufficientException,
)
from app.modules.orders.models import Order, OrderItem
from app.modules.orders.schemas import OrderCreate
from app.modules.products.exceptions import ProductVariantNotFoundException
from app.modules.products.models import Product, ProductVariant
from app.modules.users.models import User
from app.shared.enums import OrderStatus

logger = logging.getLogger(__name__)


class OrderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_by_id(
        self,
        order_id: int,
        include_items: bool = False,
        for_update: bool = False,
    ) -> Order | None:
        query = select(Order).where(Order.id == order_id)
        if include_items:
            query = query.options(selectinload(Order.items))
        if for_update:
            query = query.with_for_update()
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_variants_for_update(
        self,
        variant_ids: list[int],
    ) -> list[ProductVariant]:
        ordered_ids = sorted(set(variant_ids))
        if not ordered_ids:
            return []

        query = (
            select(ProductVariant)
            .options(joinedload(ProductVariant.product).joinedload(Product.category))
            .where(ProductVariant.id.in_(ordered_ids))
            .order_by(ProductVariant.id.asc())
            .with_for_update(of=ProductVariant)
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def _get_cart_with_items_for_update(self, user_id: int) -> Cart | None:
        query = (
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(selectinload(Cart.items))
            .with_for_update()
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    def _validate_variant_active(
        self,
        variant: ProductVariant | None,
        variant_id: int,
    ) -> ProductVariant:
        if (
            variant is None
            or not variant.is_active
            or variant.product is None
            or not variant.product.is_active
            or variant.product.category is None
            or not variant.product.category.is_active
        ):
            logger.warning(
                "variant_id=%s reason=product_variant_not_found_or_inactive",
                variant_id,
            )
            raise ProductVariantNotFoundException()
        return variant

    async def _restore_order_stock(self, order: Order) -> None:
        qty_by_variant: dict[int, int] = {}
        for item in order.items:
            if item.product_variant_id is None:
                continue
            qty_by_variant[item.product_variant_id] = (
                qty_by_variant.get(item.product_variant_id, 0) + item.quantity
            )

        if not qty_by_variant:
            return

        variants = await self._get_variants_for_update(list(qty_by_variant.keys()))
        variants_by_id = {v.id: v for v in variants}

        for variant_id, quantity in qty_by_variant.items():
            variant = variants_by_id.get(variant_id)
            if variant is not None:
                variant.stock_quantity += quantity

    async def _deduct_order_stock(self, order: Order) -> None:
        qty_by_variant: dict[int, int] = {}
        for item in order.items:
            if item.product_variant_id is None:
                logger.warning(
                    "order_id=%s order_item_id=%s reason=order_variant_deleted",
                    order.id,
                    item.id,
                )
                raise ProductVariantNotFoundException(
                    "One or more product variants in this order no longer exist."
                )
            qty_by_variant[item.product_variant_id] = (
                qty_by_variant.get(item.product_variant_id, 0) + item.quantity
            )

        if not qty_by_variant:
            return

        variants = await self._get_variants_for_update(list(qty_by_variant.keys()))
        variants_by_id = {v.id: v for v in variants}

        for variant_id, quantity in qty_by_variant.items():
            variant = self._validate_variant_active(
                variants_by_id.get(variant_id),
                variant_id,
            )
            if variant.stock_quantity < quantity:
                logger.warning(
                    "order_id=%s variant_id=%s requested=%s available=%s reason=insufficient_stock",
                    order.id,
                    variant_id,
                    quantity,
                    variant.stock_quantity,
                )
                raise StockInsufficientException(
                    f"Insufficient stock for product variant {variant_id}."
                )
            variant.stock_quantity -= quantity

    async def get_all_orders(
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
        query = query.order_by(
            sort_column.asc() if order == "asc" else sort_column.desc()
        )

        offset = (page - 1) * limit
        orders_result = await self.session.execute(query.offset(offset).limit(limit))
        orders = list(orders_result.scalars().all())

        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()
        return orders, total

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
        order = await self._get_by_id(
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

        try:
            cart: Cart | None = None
            qty_by_variant: dict[int, int] = {}

            if user is not None:
                cart = await self._get_cart_with_items_for_update(user.id)
                if cart is None or not cart.items:
                    logger.warning("user_id=%s reason=empty_cart", user.id)
                    raise EmptyOrderItemsException("Your cart is empty.")
                for item in cart.items:
                    qty_by_variant[item.product_variant_id] = (
                        qty_by_variant.get(item.product_variant_id, 0) + item.quantity
                    )
            else:
                if not data.items:
                    logger.warning("reason=empty_guest_order_items")
                    raise EmptyOrderItemsException(
                        "An order must contain at least one item."
                    )
                for item in data.items:
                    qty_by_variant[item.product_variant_id] = (
                        qty_by_variant.get(item.product_variant_id, 0) + item.quantity
                    )

            variants = await self._get_variants_for_update(list(qty_by_variant.keys()))
            variants_by_id = {v.id: v for v in variants}

            subtotal = Decimal("0.00")
            delivery_fee = Decimal("500.00")
            order_items: list[OrderItem] = []

            for variant_id, quantity in qty_by_variant.items():
                variant = self._validate_variant_active(
                    variants_by_id.get(variant_id),
                    variant_id,
                )
                if variant.stock_quantity < quantity:
                    logger.warning(
                        "user_id=%s variant_id=%s requested=%s available=%s reason=insufficient_stock",
                        user_id,
                        variant_id,
                        quantity,
                        variant.stock_quantity,
                    )
                    raise StockInsufficientException(
                        f"Insufficient stock for product variant {variant_id}."
                    )

                variant.stock_quantity -= quantity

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

            self.session.add(order)

            if cart is not None:
                await self.session.execute(
                    delete(CartItem).where(CartItem.cart_id == cart.id)
                )

            await self.session.commit()
            await self.session.refresh(order)
            logger.info(
                "order_id=%s user_id=%s total=%s reason=order_created",
                order.id,
                user_id,
                total,
            )
            return order
        except Exception:
            await self.session.rollback()
            logger.exception("user_id=%s reason=order_creation_failed", user_id)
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
                include_items=True,
                for_update=True,
                actor=actor,
            )

            current_status = OrderStatus(order.status)

            if current_status == OrderStatus.CANCELLED:
                logger.info(
                    "order_id=%s actor_id=%s reason=order_already_cancelled",
                    order_id,
                    actor.id,
                )
                return order

            if not actor.is_admin and current_status != OrderStatus.PENDING:
                logger.warning(
                    "order_id=%s actor_id=%s status=%s reason=cancel_non_pending_forbidden",
                    order_id,
                    actor.id,
                    current_status,
                )
                raise InvalidOrderStatusTransitionException(
                    "Only pending orders can be cancelled."
                )

            await self._restore_order_stock(order)
            order.status = OrderStatus.CANCELLED

            await self.session.commit()
            await self.session.refresh(order)
            logger.info(
                "order_id=%s actor_id=%s reason=order_cancelled",
                order_id,
                actor.id,
            )
            return order
        except Exception:
            await self.session.rollback()
            logger.exception(
                "order_id=%s actor_id=%s reason=order_cancellation_failed",
                order_id,
                actor.id,
            )
            raise

    async def update_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order:
        try:
            order = await self.get_order_by_id(
                order_id,
                include_items=True,
                for_update=True,
            )

            current_status = OrderStatus(order.status)

            if current_status == status:
                logger.info(
                    "order_id=%s status=%s reason=order_status_unchanged",
                    order_id,
                    status,
                )
                return order

            if (
                current_status != OrderStatus.CANCELLED
                and status == OrderStatus.CANCELLED
            ):
                await self._restore_order_stock(order)
            elif (
                current_status == OrderStatus.CANCELLED
                and status != OrderStatus.CANCELLED
            ):
                await self._deduct_order_stock(order)

            order.status = status
            await self.session.commit()
            await self.session.refresh(order)
            logger.info(
                "order_id=%s old_status=%s new_status=%s reason=order_status_updated",
                order_id,
                current_status,
                status,
            )
            return order
        except Exception:
            await self.session.rollback()
            logger.exception(
                "order_id=%s target_status=%s reason=order_status_update_failed",
                order_id,
                status,
            )
            raise
