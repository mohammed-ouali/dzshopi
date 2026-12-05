
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(
    url=settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)


SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


from app.modules.products.models import Product, ProductVariant, ProductImage
from app.modules.categories.models import Category
from app.modules.users.models import User
from app.modules.carts.models import Cart, CartItem
from app.modules.wishlists.models import Wishlist, WishlistItem
from app.modules.orders.models import Order, OrderItem
from app.modules.reviews.models import Review


async def get_db():
    async with SessionLocal() as session:
        yield session
