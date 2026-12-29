import logging

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.orders.models import Order, OrderItem
from app.modules.products.exceptions import (
    ProductInactiveException,
    ProductNotFoundException,
)
from app.modules.products.models import Product, ProductVariant
from app.modules.reviews.exceptions import (
    ReviewAlreadyExistsException,
    ReviewForbiddenException,
    ReviewNotAllowedException,
    ReviewNotFoundException,
)
from app.modules.reviews.models import Review
from app.modules.reviews.schemas import ReviewCreate, ReviewUpdate
from app.modules.users.exceptions import UserNotFoundException
from app.modules.users.models import User

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_by_id(
        self,
        review_id: int,
        load_relations: bool = False,
    ) -> Review | None:
        query = select(Review).where(Review.id == review_id)
        if load_relations:
            query = query.options(
                selectinload(Review.user),
                selectinload(Review.product),
            )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_by_user_and_product(
        self,
        user_id: int,
        product_id: int,
    ) -> Review | None:
        query = select(Review).where(
            Review.user_id == user_id,
            Review.product_id == product_id,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_product_by_id(self, product_id: int) -> Product | None:
        query = select(Product).where(Product.id == product_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_user_by_id(self, user_id: int) -> User | None:
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _has_user_ordered_product(
        self,
        user_id: int,
        product_id: int,
    ) -> bool:
        query = (
            select(OrderItem.id)
            .join(Order, OrderItem.order_id == Order.id)
            .join(ProductVariant, OrderItem.product_variant_id == ProductVariant.id)
            .where(
                Order.user_id == user_id,
                ProductVariant.product_id == product_id,
            )
            .limit(1)
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def get_all(
        self,
        is_active: bool | None = None,
        product_id: int | None = None,
        user_id: int | None = None,
        rating: int | None = None,
    ) -> list[Review]:
        query = select(Review)
        if is_active is not None:
            query = query.where(Review.is_active == is_active)
        if product_id is not None:
            query = query.where(Review.product_id == product_id)
        if user_id is not None:
            query = query.where(Review.user_id == user_id)
        if rating is not None:
            query = query.where(Review.rating == rating)
        query = query.order_by(Review.id)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_product_reviews(
        self,
        product_id: int,
        is_active: bool | None = True,
    ) -> list[Review]:
        product = await self._get_product_by_id(product_id)
        if product is None or (is_active is True and not product.is_active):
            logger.warning("product_id=%s reason=product_not_found", product_id)
            raise ProductNotFoundException()

        query = select(Review).where(Review.product_id == product_id)
        if is_active is not None:
            query = query.where(Review.is_active == is_active)
        query = query.order_by(Review.id)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_user_reviews(
        self,
        user_id: int,
        is_active: bool | None = None,
    ) -> list[Review]:
        user = await self._get_user_by_id(user_id)
        if user is None:
            logger.warning("user_id=%s reason=user_not_found", user_id)
            raise UserNotFoundException(f"User with id {user_id} not found")

        query = select(Review).where(Review.user_id == user_id)
        if is_active is not None:
            query = query.where(Review.is_active == is_active)
        query = query.order_by(Review.id)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(
        self,
        review_id: int,
        is_admin: bool = False,
    ) -> Review:
        review = await self._get_by_id(review_id)
        if review is None or (not is_admin and not review.is_active):
            logger.warning("review_id=%s reason=review_not_found", review_id)
            raise ReviewNotFoundException()
        return review

    async def create(self, user_id: int, data: ReviewCreate) -> Review:
        product = await self._get_product_by_id(data.product_id)
        if product is None:
            logger.warning("product_id=%s reason=product_not_found", data.product_id)
            raise ProductNotFoundException()

        if not product.is_active:
            logger.warning(
                "user_id=%s product_id=%s reason=product_inactive",
                user_id,
                data.product_id,
            )
            raise ProductInactiveException("Cannot create a review for an inactive product.")

        has_ordered = await self._has_user_ordered_product(user_id, data.product_id)
        if not has_ordered:
            logger.warning(
                "user_id=%s product_id=%s reason=product_not_ordered",
                user_id,
                data.product_id,
            )
            raise ReviewNotAllowedException()

        existing = await self._get_by_user_and_product(user_id, data.product_id)
        if existing is not None:
            logger.warning(
                "user_id=%s product_id=%s reason=review_already_exists",
                user_id,
                data.product_id,
            )
            raise ReviewAlreadyExistsException()

        try:
            review = Review(
                user_id=user_id,
                product_id=data.product_id,
                rating=data.rating,
                comment=data.comment,
                is_active=True,
            )
            self.session.add(review)
            await self.session.commit()
            await self.session.refresh(review)
            logger.info(
                "review_id=%s user_id=%s product_id=%s reason=review_created",
                review.id,
                user_id,
                data.product_id,
            )
            return review
        except IntegrityError:
            await self.session.rollback()
            logger.warning(
                "user_id=%s product_id=%s reason=review_integrity_error",
                user_id,
                data.product_id,
            )
            raise ReviewAlreadyExistsException()
        except Exception:
            await self.session.rollback()
            logger.exception(
                "user_id=%s product_id=%s reason=review_creation_failed",
                user_id,
                data.product_id,
            )
            raise

    async def update(
        self,
        review_id: int,
        current_user: User,
        data: ReviewUpdate,
    ) -> Review:
        review = await self._get_by_id(review_id)
        if review is None:
            logger.warning("review_id=%s reason=review_not_found", review_id)
            raise ReviewNotFoundException()

        if review.user_id != current_user.id:
            logger.warning(
                "review_id=%s actor_id=%s owner_id=%s reason=review_update_forbidden",
                review_id,
                current_user.id,
                review.user_id,
            )
            raise ReviewForbiddenException("You can only update your own review.")

        if not review.is_active:
            logger.warning(
                "review_id=%s user_id=%s reason=review_inactive",
                review_id,
                current_user.id,
            )
            raise ReviewNotFoundException()

        update_data = data.model_dump(exclude_unset=True)

        try:
            for field, value in update_data.items():
                setattr(review, field, value)

            await self.session.commit()
            await self.session.refresh(review)
            logger.info(
                "review_id=%s user_id=%s reason=review_updated",
                review_id,
                current_user.id,
            )
            return review
        except Exception:
            await self.session.rollback()
            logger.exception(
                "review_id=%s user_id=%s reason=review_update_failed",
                review_id,
                current_user.id,
            )
            raise

    async def deactivate(self, review_id: int, current_user: User) -> None:
        review = await self._get_by_id(review_id)
        if review is None:
            logger.warning("review_id=%s reason=review_not_found", review_id)
            raise ReviewNotFoundException()

        if not current_user.is_admin and review.user_id != current_user.id:
            logger.warning(
                "review_id=%s actor_id=%s owner_id=%s reason=review_deactivate_forbidden",
                review_id,
                current_user.id,
                review.user_id,
            )
            raise ReviewForbiddenException("You can only deactivate your own review.")

        if not review.is_active:
            logger.info(
                "review_id=%s reason=review_already_inactive",
                review_id,
            )
            return

        try:
            review.is_active = False
            await self.session.commit()
            logger.info(
                "review_id=%s actor_id=%s reason=review_deactivated",
                review_id,
                current_user.id,
            )
        except Exception:
            await self.session.rollback()
            logger.exception(
                "review_id=%s reason=review_deactivation_failed",
                review_id,
            )
            raise

    async def activate(self, review_id: int) -> None:
        review = await self._get_by_id(review_id, load_relations=True)
        if review is None:
            logger.warning("review_id=%s reason=review_not_found", review_id)
            raise ReviewNotFoundException()

        if review.is_active:
            logger.info(
                "review_id=%s reason=review_already_active",
                review_id,
            )
            return

        if not review.user.is_active:
            raise UserNotFoundException()

        if not review.product.is_active:
            raise ProductNotFoundException()

        try:
            review.is_active = True
            await self.session.commit()
            logger.info(
                "review_id=%s reason=review_activated",
                review_id,
            )
        except Exception:
            await self.session.rollback()
            logger.exception(
                "review_id=%s reason=review_activation_failed",
                review_id,
            )
            raise
