import logging

from app.modules.carts.exceptions import (
    CartAlreadyExistsException,
    CartItemAlreadyExistsException,
    CartItemNotFoundException,
    CartNotFoundException,
    InsufficientStockErrorException,
)
from app.modules.carts.models import Cart, CartItem
from app.modules.carts.repository import CartItemRepository, CartRepository
from app.modules.carts.schemas import (
    CartCreate,
    CartItemCreate,
    CartItemUpdate,
    CartUpdate,
)
from app.modules.products.exceptions import ProductVariantNotFoundException
from app.modules.products.models import ProductVariant

logger = logging.getLogger(__name__)


class CartService:
    def __init__(
        self,
        repository: CartRepository,
        item_repository: CartItemRepository,
    ) -> None:
        self.repository = repository
        self.item_repository = item_repository

    async def _ensure_active_variant(self, variant_id: int) -> ProductVariant:
        variant = await self.item_repository.get_product_variant_by_id(variant_id)
        if variant is None or not variant.is_active:
            logger.warning("variant_id=%s reason=product_variant_not_found", variant_id)
            raise ProductVariantNotFoundException()
        return variant

    # Carts

    async def get_all(
        self,
        page: int = 1,
        limit: int = 10,
    ) -> tuple[list[Cart], int]:
        return await self.repository.get_all(page=page, limit=limit)

    async def get_by_id(self, cart_id: int) -> Cart:
        cart = await self.repository.get_by_id(cart_id)
        if cart is None:
            logger.warning("cart_id=%s reason=cart_not_found", cart_id)
            raise CartNotFoundException()
        return cart

    async def get_by_user_id(self, user_id: int) -> Cart:
        cart = await self.repository.get_by_user_id(user_id)
        if cart is None:
            logger.warning("user_id=%s reason=cart_not_found", user_id)
            raise CartNotFoundException()
        return cart

    async def get_or_create_for_user(self, user_id: int) -> Cart:
        cart = await self.repository.get_by_user_id(user_id)
        if cart is not None:
            return cart

        cart = Cart(user_id=user_id)
        created = await self.repository.create(cart)
        await self.repository.session.commit()
        return created

    async def create(self, data: CartCreate) -> Cart:
        existing = await self.repository.get_by_user_id(data.user_id)
        if existing is not None:
            logger.warning("user_id=%s reason=cart_already_exists", data.user_id)
            raise CartAlreadyExistsException()

        cart = Cart(user_id=data.user_id)
        created = await self.repository.create(cart)
        await self.repository.session.commit()
        return created

    async def update(self, cart_id: int, data: CartUpdate) -> Cart:
        cart = await self.get_by_id(cart_id)
        update_data = data.model_dump(exclude_unset=True)

        if "user_id" in update_data and update_data["user_id"] != cart.user_id:
            existing = await self.repository.get_by_user_id(update_data["user_id"])
            if existing is not None:
                logger.warning(
                    "cart_id=%s user_id=%s reason=cart_already_exists",
                    cart_id,
                    update_data["user_id"],
                )
                raise CartAlreadyExistsException()

        for field, value in update_data.items():
            setattr(cart, field, value)

        updated = await self.repository.update(cart)
        await self.repository.session.commit()
        return updated

    async def delete(self, cart_id: int) -> None:
        cart = await self.get_by_id(cart_id)
        await self.repository.delete(cart)
        await self.repository.session.commit()

    # Cart Items

    async def get_items(
        self,
        cart_id: int,
        page: int = 1,
        limit: int = 10,
    ) -> tuple[list[CartItem], int]:
        await self.get_by_id(cart_id)
        return await self.item_repository.get_list(
            cart_id=cart_id,
            page=page,
            limit=limit,
        )

    async def get_item_by_id(self, cart_id: int, item_id: int) -> CartItem:
        item = await self.item_repository.get_by_id(item_id, cart_id=cart_id)
        if item is None:
            logger.warning("cart_id=%s item_id=%s reason=cart_item_not_found", cart_id, item_id)
            raise CartItemNotFoundException()
        return item

    async def create_item(self, cart_id: int, data: CartItemCreate) -> CartItem:
        await self.get_by_id(cart_id)
        variant = await self._ensure_active_variant(data.product_variant_id)

        existing = await self.item_repository.get_by_cart_and_variant(
            cart_id,
            data.product_variant_id,
        )
        if existing is not None:
            logger.warning(
                "cart_id=%s variant_id=%s reason=cart_item_already_exists",
                cart_id,
                data.product_variant_id,
            )
            raise CartItemAlreadyExistsException()

        if data.quantity > variant.stock_quantity:
            logger.warning(
                "cart_id=%s variant_id=%s requested=%s available=%s reason=insufficient_stock",
                cart_id,
                data.product_variant_id,
                data.quantity,
                variant.stock_quantity,
            )
            raise InsufficientStockErrorException()

        item = CartItem(
            cart_id=cart_id,
            product_variant_id=data.product_variant_id,
            quantity=data.quantity,
        )
        created = await self.item_repository.create(item)
        await self.item_repository.session.commit()
        return created

    async def update_item(
        self,
        cart_id: int,
        item_id: int,
        data: CartItemUpdate,
    ) -> CartItem:
        item = await self.get_item_by_id(cart_id, item_id)
        update_data = data.model_dump(exclude_unset=True)

        if (
            "product_variant_id" in update_data
            and update_data["product_variant_id"] != item.product_variant_id
        ):
            existing = await self.item_repository.get_by_cart_and_variant(
                cart_id,
                update_data["product_variant_id"],
            )
            if existing is not None:
                logger.warning(
                    "cart_id=%s item_id=%s variant_id=%s reason=cart_item_already_exists",
                    cart_id,
                    item_id,
                    update_data["product_variant_id"],
                )
                raise CartItemAlreadyExistsException()

        target_variant_id = update_data.get(
            "product_variant_id",
            item.product_variant_id,
        )
        target_quantity = update_data.get("quantity", item.quantity)

        variant = await self._ensure_active_variant(target_variant_id)
        if target_quantity > variant.stock_quantity:
            logger.warning(
                "cart_id=%s item_id=%s variant_id=%s requested=%s available=%s "
                "reason=insufficient_stock",
                cart_id,
                item_id,
                target_variant_id,
                target_quantity,
                variant.stock_quantity,
            )
            raise InsufficientStockErrorException()

        for field, value in update_data.items():
            setattr(item, field, value)

        updated = await self.item_repository.update(item)
        await self.item_repository.session.commit()
        return updated

    async def delete_item(self, cart_id: int, item_id: int) -> None:
        item = await self.get_item_by_id(cart_id, item_id)
        await self.item_repository.delete(item)
        await self.item_repository.session.commit()

    async def clear_cart(self, cart_id: int) -> None:
        await self.get_by_id(cart_id)
        await self.item_repository.clear_cart(cart_id)
        await self.item_repository.session.commit()
