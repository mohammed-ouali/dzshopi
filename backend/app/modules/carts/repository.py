from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.carts.models import Cart, CartItem
from app.modules.products.models import ProductVariant


class CartRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all(
        self,
        page: int = 1,
        limit: int = 10,
    ) -> tuple[list[Cart], int]:
        count_query = select(func.count()).select_from(Cart)
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        query = (
            select(Cart)
            .options(selectinload(Cart.items))
            .order_by(Cart.id)
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all()), total

    async def get_by_id(self, cart_id: int) -> Cart | None:
        query = (
            select(Cart)
            .where(Cart.id == cart_id)
            .options(selectinload(Cart.items))
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: int) -> Cart | None:
        query = (
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(selectinload(Cart.items))
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create(self, cart: Cart) -> Cart:
        self.session.add(cart)
        await self.session.flush()
        await self.session.refresh(cart, attribute_names=["items"])
        return cart

    async def update(self, cart: Cart) -> Cart:
        await self.session.flush()
        await self.session.refresh(cart)
        await self.session.refresh(cart, attribute_names=["items"])
        return cart

    async def delete(self, cart: Cart) -> None:
        await self.session.delete(cart)
        await self.session.flush()


class CartItemRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_list(
        self,
        cart_id: int,
        page: int = 1,
        limit: int = 10,
    ) -> tuple[list[CartItem], int]:
        filters = [CartItem.cart_id == cart_id]

        count_query = select(func.count()).select_from(CartItem).where(*filters)
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        query = (
            select(CartItem)
            .where(*filters)
            .order_by(CartItem.id)
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all()), total

    async def get_by_id(
        self,
        item_id: int,
        cart_id: int | None = None,
    ) -> CartItem | None:
        query = select(CartItem).where(CartItem.id == item_id)
        if cart_id is not None:
            query = query.where(CartItem.cart_id == cart_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_cart_and_variant(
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

    async def get_product_variant_by_id(
        self,
        variant_id: int,
    ) -> ProductVariant | None:
        query = select(ProductVariant).where(ProductVariant.id == variant_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create(self, item: CartItem) -> CartItem:
        self.session.add(item)
        await self.session.flush()
        await self.session.refresh(item)
        return item

    async def update(self, item: CartItem) -> CartItem:
        await self.session.flush()
        await self.session.refresh(item)
        return item

    async def delete(self, item: CartItem) -> None:
        await self.session.delete(item)
        await self.session.flush()

    async def clear_cart(self, cart_id: int) -> None:
        query = delete(CartItem).where(CartItem.cart_id == cart_id)
        await self.session.execute(query)
        await self.session.flush()
