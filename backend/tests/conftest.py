import os
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app

# Ensure all models are registered with Base.metadata
from app.modules.carts.models import Cart, CartItem  # noqa: F401
from app.modules.categories.models import Category  # noqa: F401
from app.modules.categories.schemas import CategoryResponse
from app.modules.orders.models import Order, OrderItem  # noqa: F401
from app.modules.products.dependencies import get_storage
from app.modules.products.models import Product, ProductImage, ProductVariant  # noqa: F401
from app.modules.products.schemas import ProductResponse
from app.modules.reviews.models import Review  # noqa: F401
from app.modules.users.models import User  # noqa: F401
from app.modules.users.schemas import UserResponse
from app.modules.wishlists.models import Wishlist, WishlistItem  # noqa: F401
from tests.helpers import user_payload

TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/dzshopi_test"),
)


@pytest_asyncio.fixture
async def api_client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(
        TEST_DB_URL,
        echo=False,
        pool_pre_ping=True,
    )
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def init_tables(test_engine):
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session(test_engine, init_tables) -> AsyncGenerator[AsyncSession, None]:
    connection = await test_engine.connect()
    transaction = await connection.begin()

    session_factory = async_sessionmaker(
        bind=connection,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    session = session_factory()

    yield session

    await session.close()
    await transaction.rollback()
    await connection.close()


@pytest_asyncio.fixture
async def mock_storage() -> MagicMock:
    storage = MagicMock()
    storage.upload = AsyncMock(return_value=("https://ik.imagekit.io/test/img.jpg", "mock_file_id"))
    storage.delete = AsyncMock(return_value=None)
    return storage


@pytest_asyncio.fixture
async def client(
    db_session: AsyncSession,
    mock_storage: MagicMock,
) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_storage] = lambda: mock_storage

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def create_user(client: AsyncClient):
    async def _create_user(
        email: str = "john@example.com",
        password: str = "Password123!",
        first_name: str = "John",
        last_name: str = "Doe",
    ) -> UserResponse:
        resp = await client.post(
            "/api/v1/users",
            json=user_payload(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            ),
        )
        assert resp.status_code == 201
        return UserResponse.model_validate(resp.json())

    return _create_user


@pytest_asyncio.fixture
async def create_category(client: AsyncClient):
    async def _create_category(
        name: str = "Electronics",
        description: str | None = None,
        is_active: bool = True,
    ) -> CategoryResponse:
        resp = await client.post(
            "/api/v1/categories",
            json={
                "name": name,
                "description": description,
                "is_active": is_active,
            },
        )
        assert resp.status_code == 201
        return CategoryResponse.model_validate(resp.json())

    return _create_category


@pytest_asyncio.fixture
async def create_product(client: AsyncClient):
    async def _create_product(
        category_id: int,
        name: str = "Phone 1",
        description: str | None = "A sleek smartphone.",
        is_active: bool = True,
    ) -> ProductResponse:
        resp = await client.post(
            "/api/v1/products",
            json={
                "name": name,
                "category_id": category_id,
                "description": description,
                "is_active": is_active,
            },
        )
        assert resp.status_code == 201
        return ProductResponse.model_validate(resp.json())

    return _create_product
