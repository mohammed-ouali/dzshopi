import logging

from app.core.security import get_password_hash
from app.modules.users.exceptions import EmailAlreadyExistsException, UserNotFoundException
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate, UserResponse, UserUpdate
from app.shared.pagination import PaginatedResponse

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def get_all_users(
        self,
        page: int = 1,
        limit: int = 10,
        q: str | None = None,
        sort_by: str | None = None,
        order: str | None = None,
        is_active: bool | None = True,
    ) -> PaginatedResponse[UserResponse]:
        items, total = await self.repository.get_all(
            page=page,
            limit=limit,
            q=q,
            sort_by=sort_by,
            order=order,
            is_active=is_active,
        )

        return PaginatedResponse[UserResponse](items=items, total=total, page=page, limit=limit)

    async def get_user_by_id(self, user_id: int) -> UserResponse:
        user = await self.repository.get_by_id(user_id)
        if not user or user.is_active is False:
            logger.warning("user_id=%s reason=user_not_found", user_id)
            raise UserNotFoundException(f"User with id {user_id} not found")
        return user

    async def create_user(self, user_create: UserCreate) -> UserResponse:
        existing_user = await self.repository.get_by_email(user_create.email)
        if existing_user:
            logger.warning("email=%s reason=email_already_exists", user_create.email)
            raise EmailAlreadyExistsException(f"User with email {user_create.email} already exists")
        user = User(
            first_name=user_create.first_name,
            last_name=user_create.last_name,
            email=user_create.email,
            password_hash=get_password_hash(user_create.password),
            is_active=True,
        )
        created_user = await self.repository.create(user)
        await self.repository.session.commit()
        return created_user

    async def update_user(
        self,
        user_id: int,
        user_update: UserUpdate,
        actor: User,
    ) -> UserResponse:
        if not actor.is_admin and actor.id != user_id:
            logger.warning(
                "actor_id=%s target_user_id=%s reason=unauthorized_user_update",
                actor.id,
                user_id,
            )
            raise UserNotFoundException(f"User with id {user_id} not found")
        user = await self.get_user_by_id(user_id)
        if user_update.email and user_update.email != user.email:
            existing_user = await self.repository.get_by_email(user_update.email)
            if existing_user:
                logger.warning(
                    "user_id=%s email=%s reason=email_already_exists",
                    user_id,
                    user_update.email,
                )
                raise EmailAlreadyExistsException(
                    f"User with email {user_update.email} already exists"
                )
        for field, value in user_update.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        updated_user = await self.repository.update(user)
        await self.repository.session.commit()
        return updated_user

    async def delete_user(self, user_id: int, actor: User) -> None:
        if not actor.is_admin and actor.id != user_id:
            logger.warning(
                "actor_id=%s target_user_id=%s reason=unauthorized_user_delete",
                actor.id,
                user_id,
            )
            raise UserNotFoundException(f"User with id {user_id} not found")
        user = await self.get_user_by_id(user_id)
        await self.repository.delete(user)
        await self.repository.session.commit()
