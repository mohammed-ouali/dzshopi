import logging

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.categories.exceptions import (
    CategoryNameAlreadyExistsException,
    CategoryNotFoundException,
)
from app.modules.categories.models import Category
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate
from backend.app.modules.products.models import Product, ProductVariant

logger = logging.getLogger(__name__)


class CategoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_by_id(self, category_id: int) -> Category | None:
        query = select(Category).where(Category.id == category_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_by_name(self, name: str) -> Category | None:
        query = select(Category).where(Category.name == name)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_all(self, is_active: bool | None = None) -> list[Category]:
        query = select(Category)
        if is_active is not None:
            query = query.where(Category.is_active == is_active)
        query = query.order_by(Category.id)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, category_id: int) -> Category:
        category = await self._get_by_id(category_id)
        if category is None:
            logger.warning("category_id=%s reason=category_not_found", category_id)
            raise CategoryNotFoundException()
        return category

    async def create(self, data: CategoryCreate) -> Category:
        existing = await self._get_by_name(data.name)
        if existing is not None:
            logger.warning("name=%s reason=category_name_already_exists", data.name)
            raise CategoryNameAlreadyExistsException()

        category = Category(
            name=data.name,
            description=data.description,
            is_active=data.is_active,
        )
        self.session.add(category)
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def update(self, category_id: int, data: CategoryUpdate) -> Category:
        category = await self.get_by_id(category_id)
        update_data = data.model_dump(exclude_unset=True)

        if "name" in update_data and update_data["name"] != category.name:
            existing = await self._get_by_name(update_data["name"])
            if existing is not None:
                logger.warning(
                    "category_id=%s name=%s reason=category_name_already_exists",
                    category_id,
                    update_data["name"],
                )
                raise CategoryNameAlreadyExistsException()

        for field, value in update_data.items():
            setattr(category, field, value)

        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def deactivate(self, category_id: int) -> None:
        category = await self.get_by_id(category_id)
    
        if not category.is_active:
            logger.info(
                "category_id=%s reason=category_already_inactive",
                category_id,
            )
            return
    
        try:
            category.is_active = False
    
            product_ids = select(Product.id).where(
                Product.category_id == category_id
            )
    
            await self.session.execute(
                update(Product)
                .where(Product.category_id == category_id)
                .values(is_active=False)
            )
    
            await self.session.execute(
                update(ProductVariant)
                .where(ProductVariant.product_id.in_(product_ids))
                .values(is_active=False)
            )
    
            await self.session.commit()
    
            logger.info(
                "category_id=%s reason=category_deactivated",
                category_id,
            )
    
        except Exception:
            await self.session.rollback()
            logger.exception(
                "category_id=%s reason=category_deactivation_failed",
                category_id,
            )
            raise
    
    
    async def activate(self, category_id: int) -> None:
        category = await self.get_by_id(category_id)
    
        if category.is_active:
            logger.info(
                "category_id=%s reason=category_already_active",
                category_id,
            )
            return
    
        try:
            category.is_active = True
            await self.session.commit()
    
            logger.info(
                "category_id=%s reason=category_activated",
                category_id,
            )
    
        except Exception:
            await self.session.rollback()
            logger.exception(
                "category_id=%s reason=category_activation_failed",
                category_id,
            )
            raise
        
            
    
    
    