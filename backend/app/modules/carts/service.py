import logging

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.modules.carts.exceptions import (
    CartItemNotFoundException,
    CartNotFoundException,
)
from app.modules.carts.models import Cart, CartItem
from app.modules.carts.schemas import CartItemAdd, CartItemUpdate
from app.modules.products.exceptions import ProductVariantNotFoundException
from app.modules.products.models import ProductVariant

logger = logging.getLogger(__name__)


class CartService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # Private lookup helpers

    async def _get_cart_by_user_id(self, user_id: int) -> Cart | None:
        query = (
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(selectinload(Cart.items))
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_item_by_id(self, cart_id: int, item_id: int) -> CartItem | None:
        query = select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart_id,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_item_by_cart_and_variant(
        self,
        cart_id: int,
        product_variant_id: int,
    ) -> CartItem | None:
        query = select(CartItem).where(
            CartItem.cart_id == cart_id,
            CartItem.product_variant_id == product_variant_id,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _ensure_active_variant(self, variant_id: int) -> ProductVariant:
        query = (
            select(ProductVariant)
            .where(ProductVariant.id == variant_id)
            .options(joinedload(ProductVariant.product))
        )
        result = await self.session.execute(query)
        variant = result.scalar_one_or_none()
        if variant is None or not variant.is_active or not variant.product.is_active:
            logger.warning(
                "variant_id=%s reason=product_variant_not_found_or_inactive",
                variant_id,
            )
            raise ProductVariantNotFoundException()
        return variant

    # Cart

    async def get_cart(self, user_id: int) -> Cart:
        cart = await self._get_cart_by_user_id(user_id)
        if cart is None:
            logger.warning("user_id=%s reason=cart_not_found", user_id)
            raise CartNotFoundException()
        return cart

    # Cart Items

    async def add_item(self, user_id: int, data: CartItemAdd) -> CartItem:
        cart = await self.get_cart(user_id)
        await self._ensure_active_variant(data.product_variant_id)

        existing = await self._get_item_by_cart_and_variant(
            cart.id,
            data.product_variant_id,
        )

        try:
            if existing is not None:
                existing.quantity += data.quantity
                await self.session.commit()
                await self.session.refresh(existing)
                logger.info(
                    "user_id=%s cart_id=%s item_id=%s variant_id=%s quantity=%s "
                    "reason=cart_item_quantity_incremented",
                    user_id,
                    cart.id,
                    existing.id,
                    data.product_variant_id,
                    existing.quantity,
                )
                return existing

            item = CartItem(
                cart_id=cart.id,
                product_variant_id=data.product_variant_id,
                quantity=data.quantity,
            )
            self.session.add(item)
            await self.session.commit()
            await self.session.refresh(item)
            logger.info(
                "user_id=%s cart_id=%s item_id=%s variant_id=%s reason=cart_item_added",
                user_id,
                cart.id,
                item.id,
                data.product_variant_id,
            )
            return item
        except Exception:
            await self.session.rollback()
            logger.exception(
                "user_id=%s cart_id=%s variant_id=%s reason=cart_item_add_failed",
                user_id,
                cart.id,
                data.product_variant_id,
            )
            raise

    async def update_item(
        self,
        user_id: int,
        item_id: int,
        data: CartItemUpdate,
    ) -> CartItem:
        cart = await self.get_cart(user_id)
        item = await self._get_item_by_id(cart.id, item_id)
        if item is None:
            logger.warning(
                "user_id=%s cart_id=%s item_id=%s reason=cart_item_not_found",
                user_id,
                cart.id,
                item_id,
            )
            raise CartItemNotFoundException()

        await self._ensure_active_variant(item.product_variant_id)

        try:
            item.quantity = data.quantity
            await self.session.commit()
            await self.session.refresh(item)
            logger.info(
                "user_id=%s cart_id=%s item_id=%s reason=cart_item_updated",
                user_id,
                cart.id,
                item_id,
            )
            return item
        except Exception:
            await self.session.rollback()
            logger.exception(
                "user_id=%s cart_id=%s item_id=%s reason=cart_item_update_failed",
                user_id,
                cart.id,
                item_id,
            )
            raise

    async def remove_item(self, user_id: int, item_id: int) -> None:
        cart = await self.get_cart(user_id)
        item = await self._get_item_by_id(cart.id, item_id)
        if item is None:
            logger.warning(
                "user_id=%s cart_id=%s item_id=%s reason=cart_item_not_found",
                user_id,
                cart.id,
                item_id,
            )
            raise CartItemNotFoundException()

        try:
            await self.session.delete(item)
            await self.session.commit()
            logger.info(
                "user_id=%s cart_id=%s item_id=%s reason=cart_item_removed",
                user_id,
                cart.id,
                item_id,
            )
        except Exception:
            await self.session.rollback()
            logger.exception(
                "user_id=%s cart_id=%s item_id=%s reason=cart_item_remove_failed",
                user_id,
                cart.id,
                item_id,
            )
            raise

    async def clear_cart(self, user_id: int) -> None:
        cart = await self.get_cart(user_id)

        try:
            await self.session.execute(
                delete(CartItem).where(CartItem.cart_id == cart.id)
            )
            await self.session.commit()
            logger.info(
                "user_id=%s cart_id=%s reason=cart_cleared",
                user_id,
                cart.id,
            )
        except Exception:
            await self.session.rollback()
            logger.exception(
                "user_id=%s cart_id=%s reason=cart_clear_failed",
                user_id,
                cart.id,
            )
            raise
