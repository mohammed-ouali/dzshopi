import json
import logging

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import CacheService
from app.modules.categories.exceptions import (
    CategoryNameAlreadyExistsException,
    CategoryNotFoundException,
)
from app.modules.categories.models import Category
from app.modules.categories.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.modules.products.models import Product, ProductVariant

logger = logging.getLogger(__name__)


class CategoryService:
    def __init__(
        self,
        session: AsyncSession,
        cache: CacheService,
    ) -> None:
        self.session = session
        self.cache = cache

    async def _get_by_id(self, category_id: int) -> Category | None:
        query = select(Category).where(Category.id == category_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_by_name(self, name: str) -> Category | None:
        query = select(Category).where(Category.name == name)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        is_active: bool | None = None,
    ) -> list[CategoryResponse]:

        active_key = str(is_active).lower() if is_active is not None else "all"
        cache_key = f"categories:all:{active_key}"

        cached = await self.cache.get(cache_key)

        if cached is not None:
            try:
                return [CategoryResponse.model_validate(item) for item in json.loads(cached)]
            except (ValueError, TypeError):
                logger.exception("Invalid categories cache data")

        query = select(Category)

        if is_active is not None:
            query = query.where(Category.is_active == is_active)

        query = query.order_by(Category.id)

        result = await self.session.execute(query)
        categories = list(result.scalars().all())

        responses = [CategoryResponse.model_validate(category) for category in categories]

        await self.cache.set(
            key=cache_key,
            value=json.dumps([response.model_dump(mode="json") for response in responses]),
        )

        return responses

    async def get_by_id(
        self,
        category_id: int,
        is_admin: bool = False,
    ) -> CategoryResponse:
        cache_key = f"categories:{category_id}"

        cached = await self.cache.get(cache_key)

        if cached is not None:
            try:
                response = CategoryResponse.model_validate_json(cached)
                if not is_admin and not response.is_active:
                    logger.warning(
                        "category_id=%s reason=category_not_found",
                        category_id,
                    )
                    raise CategoryNotFoundException()
                return response
            except (ValueError, TypeError):
                logger.exception(
                    "Invalid category cache data category_id=%s",
                    category_id,
                )

        category = await self._get_by_id(category_id)

        if category is None:
            logger.warning(
                "category_id=%s reason=category_not_found",
                category_id,
            )
            raise CategoryNotFoundException()

        response = CategoryResponse.model_validate(category)

        await self.cache.set(
            key=cache_key,
            value=response.model_dump_json(),
        )

        if not is_admin and not response.is_active:
            logger.warning(
                "category_id=%s reason=category_not_found",
                category_id,
            )
            raise CategoryNotFoundException()

        return response

    async def create(self, data: CategoryCreate) -> Category:
        existing = await self._get_by_name(data.name)

        if existing is not None:
            logger.warning(
                "name=%s reason=category_name_already_exists",
                data.name,
            )
            raise CategoryNameAlreadyExistsException()

        category = Category(
            name=data.name,
            description=data.description,
            is_active=data.is_active,
        )

        self.session.add(category)
        await self.session.commit()
        await self.session.refresh(category)

        await self.cache.invalidate_categories()
        await self.cache.invalidate_product_cards()

        return category

    async def update(
        self,
        category_id: int,
        data: CategoryUpdate,
    ) -> Category:

        category = await self._get_by_id(category_id)

        if category is None:
            logger.warning(
                "category_id=%s reason=category_not_found",
                category_id,
            )
            raise CategoryNotFoundException()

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

        await self.cache.invalidate_categories()
        await self.cache.invalidate_product_cards()

        return category

    async def deactivate(self, category_id: int) -> None:
        category = await self._get_by_id(category_id)

        if category is None:
            logger.warning(
                "category_id=%s reason=category_not_found",
                category_id,
            )
            raise CategoryNotFoundException()

        if not category.is_active:
            logger.info(
                "category_id=%s reason=category_already_inactive",
                category_id,
            )
            return

        try:
            category.is_active = False

            product_ids = select(Product.id).where(Product.category_id == category_id)

            await self.session.execute(
                update(Product).where(Product.category_id == category_id).values(is_active=False)
            )

            await self.session.execute(
                update(ProductVariant)
                .where(ProductVariant.product_id.in_(product_ids))
                .values(is_active=False)
            )

            await self.session.commit()

            await self.cache.invalidate_categories()
            await self.cache.invalidate_product_cards()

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
        category = await self._get_by_id(category_id)

        if category is None:
            logger.warning(
                "category_id=%s reason=category_not_found",
                category_id,
            )
            raise CategoryNotFoundException()

        if category.is_active:
            logger.info(
                "category_id=%s reason=category_already_active",
                category_id,
            )
            return

        try:
            category.is_active = True

            await self.session.commit()

            await self.cache.invalidate_categories()
            await self.cache.invalidate_product_cards()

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
