import logging

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash, verify_password
from app.modules.auth.exceptions import InvalidCredentialsException
from app.modules.carts.models import Cart
from app.modules.reviews.models import Review
from app.modules.users.exceptions import EmailAlreadyExistsException, UserNotFoundException
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate, UserResponse, UserUpdate
from app.shared.pagination import PaginatedResponse

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_by_id(self, user_id: int) -> User | None:
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_by_email(self, email: str) -> User | None:
        query = select(User).where(User.email == email)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_all_users(
        self,
        page: int = 1,
        limit: int = 10,
        q: str | None = None,
        sort_by: str | None = None,
        order: str | None = None,
        is_active: bool | None = True,
    ) -> PaginatedResponse[UserResponse]:
        query = select(User)
        count_query = select(func.count()).select_from(User)
        filters = []
        if is_active is not None:
            filters.append(User.is_active == is_active)
        if q:
            pattern = f"%{q.strip()}%"
            filters.append(
                or_(
                    User.first_name.ilike(pattern),
                    User.last_name.ilike(pattern),
                    User.email.ilike(pattern),
                )
            )

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        sort_columns = {
            "id": User.id,
            "first_name": User.first_name,
            "last_name": User.last_name,
            "email": User.email,
            "is_active": User.is_active,
        }
        sort_column = sort_columns.get(sort_by)
        if sort_column is not None:
            if order == "desc":
                query = query.order_by(sort_column.desc())
            else:
                query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(User.id.asc())

        query = query.offset((page - 1) * limit).limit(limit)
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        return PaginatedResponse[UserResponse](items=items, total=total, page=page, limit=limit)

    async def get_user_by_id(self, user_id: int) -> User:
        user = await self._get_by_id(user_id)
        if not user or user.is_active is False:
            logger.warning("user_id=%s reason=user_not_found", user_id)
            raise UserNotFoundException(f"User with id {user_id} not found")
        return user

    async def create_user(self, user_create: UserCreate) -> User:
        existing_user = await self._get_by_email(user_create.email)
        if existing_user:
            logger.warning("email=%s reason=email_already_exists", user_create.email)
            raise EmailAlreadyExistsException(f"User with email {user_create.email} already exists")

        try:
            user = User(
                first_name=user_create.first_name,
                last_name=user_create.last_name,
                email=user_create.email,
                password_hash=get_password_hash(user_create.password),
                is_active=True,
            )
            self.session.add(user)
            await self.session.flush()

            cart = Cart(user_id=user.id)
            self.session.add(cart)

            await self.session.commit()
            await self.session.refresh(user)
            logger.info("user_id=%s cart_id=%s reason=user_created", user.id, cart.id)
            return user
        except Exception:
            await self.session.rollback()
            logger.exception("email=%s reason=user_creation_failed", user_create.email)
            raise

    async def update_user(
        self,
        user_id: int,
        user_update: UserUpdate,
    ) -> User:
        user = await self.get_user_by_id(user_id)
        try:
            for field, value in user_update.model_dump(exclude_unset=True).items():
                setattr(user, field, value)
            await self.session.commit()
            await self.session.refresh(user)
            return user
        except Exception:
            await self.session.rollback()
            logger.exception("email=%s reason=user_update_failed", user_update.email)
            raise

    async def update_password(
        self,
        user_id: int,
        new_password: str,
    ) -> None:
        user = await self._get_by_id(user_id)
    
        if not user or not user.is_active:
            raise UserNotFoundException(
                f"User with id {user_id} not found"
            )
    
        try:
            user.password_hash = get_password_hash(new_password)
    
            await self.session.commit()
    
            logger.info(
                "user_id=%s reason=password_updated",
                user_id,
            )
    
        except Exception:
            await self.session.rollback()
            logger.exception(
                "user_id=%s reason=password_update_failed",
                user_id,
            )
            raise

    async def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> None:
        user = await self._get_by_id(user_id)
    
        if not user or not user.is_active:
            raise UserNotFoundException(
                f"User with id {user_id} not found"
            )
    
        if not verify_password(current_password, user.password_hash):
            raise InvalidCredentialsException()
    
        await self.update_password(
            user_id=user_id,
            new_password=new_password,
        )


    async def deactivate(self, user_id: int) -> None:
        user = await self._get_by_id(user_id)
        if user is None:
            logger.warning("user_id=%s reason=user_not_found", user_id)
            raise UserNotFoundException(f"User with id {user_id} not found")

        if not user.is_active:
            logger.info("user_id=%s reason=user_already_inactive", user_id)
            return

        try:
            user.is_active = False

            await self.session.execute(
                update(Review)
                .where(Review.user_id == user_id)
                .values(is_active=False)
            )

            await self.session.commit()
            logger.info("user_id=%s reason=user_deactivated", user_id)
        except Exception:
            await self.session.rollback()
            logger.exception("user_id=%s reason=user_deactivation_failed", user_id)
            raise

    async def activate(self, user_id: int) -> None:
        user = await self._get_by_id(user_id)
        if user is None:
            logger.warning("user_id=%s reason=user_not_found", user_id)
            raise UserNotFoundException(f"User with id {user_id} not found")

        if user.is_active:
            logger.info("user_id=%s reason=user_already_active", user_id)
            return

        try:
            user.is_active = True

            await self.session.execute(
                update(Review)
                .where(Review.user_id == user_id)
                .values(is_active=True)
            )
            await self.session.commit()
            logger.info("user_id=%s reason=user_activated", user_id)
        except Exception:
            await self.session.rollback()
            logger.exception("user_id=%s reason=user_activation_failed", user_id)
            raise
