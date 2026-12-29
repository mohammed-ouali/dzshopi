import fnmatch
import os
import time
from collections.abc import AsyncGenerator
from decimal import Decimal
from unittest.mock import AsyncMock, patch
from urllib.parse import urlparse, urlunparse

import asyncpg
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

import app.core.models  # noqa: F401 - register all ORM models on Base.metadata
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.email import get_email_service
from app.core.redis import get_redis
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.modules.carts.models import Cart
from app.modules.categories.models import Category
from app.modules.products.dependencies import get_storage
from app.modules.products.models import Product, ProductVariant
from app.modules.users.models import User


class _FakePipeline:
    def __init__(self, redis: "FakeRedis") -> None:
        self._redis = redis
        self._ops: list[tuple[str, tuple, dict]] = []

    async def __aenter__(self) -> "_FakePipeline":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None

    def set(self, key: str, value: str, ex: int | None = None, nx: bool = False) -> "_FakePipeline":
        self._ops.append(("set", (key, value), {"ex": ex, "nx": nx}))
        return self

    async def execute(self) -> list:
        results = []
        for op, args, kwargs in self._ops:
            results.append(await getattr(self._redis, op)(*args, **kwargs))
        self._ops.clear()
        return results


class FakeRedis:
    """In-memory async Redis substitute supporting the commands used by DzShopi."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}
        self._expiry: dict[str, float] = {}

    def _prune(self, key: str) -> None:
        exp = self._expiry.get(key)
        if exp is not None and time.monotonic() >= exp:
            self._store.pop(key, None)
            self._expiry.pop(key, None)

    async def ping(self) -> bool:
        return True

    async def get(self, key: str) -> str | None:
        self._prune(key)
        return self._store.get(key)

    async def set(
        self,
        key: str,
        value: str,
        ex: int | None = None,
        nx: bool = False,
    ) -> bool | None:
        self._prune(key)
        if nx and key in self._store:
            return None
        self._store[key] = str(value)
        if ex is not None:
            self._expiry[key] = time.monotonic() + ex
        else:
            self._expiry.pop(key, None)
        return True

    async def exists(self, *keys: str) -> int:
        count = 0
        for key in keys:
            self._prune(key)
            if key in self._store:
                count += 1
        return count

    async def delete(self, *keys: str) -> int:
        removed = 0
        for key in keys:
            self._prune(key)
            if key in self._store:
                self._store.pop(key, None)
                self._expiry.pop(key, None)
                removed += 1
        return removed

    async def unlink(self, *keys: str) -> int:
        return await self.delete(*keys)

    async def scan_iter(self, match: str = "*", count: int = 100):
        for key in list(self._store.keys()):
            self._prune(key)
            if key in self._store and fnmatch.fnmatch(key, match):
                yield key

    def pipeline(self, transaction: bool = True) -> _FakePipeline:
        return _FakePipeline(self)

    async def eval(self, script: str, numkeys: int, *keys_and_args):
        keys = keys_and_args[:numkeys]
        args = keys_and_args[numkeys:]

        # 1. Rate limiter script (INCR + EXPIRE on first hit)
        if 'call("INCR"' in script:
            key = keys[0]
            window = int(args[0])
            self._prune(key)
            current = int(self._store.get(key, "0")) + 1
            self._store[key] = str(current)
            if current == 1:
                self._expiry[key] = time.monotonic() + window
            return current

        # 2. Forgot-password token replacement script
        if "old_hash" in script:
            user_key = keys[0]
            token_prefix, token_hash, ttl, user_id = args
            old_hash = await self.get(user_key)
            if old_hash:
                await self.delete(f"{token_prefix}{old_hash}")
            await self.set(user_key, token_hash, ex=int(ttl))
            await self.set(f"{token_prefix}{token_hash}", str(user_id), ex=int(ttl))
            return 1

        # 3. Reset-password atomic consume script
        if "current_hash" in script:
            token_key = keys[0]
            user_prefix, token_hash = args
            user_id = await self.get(token_key)
            if not user_id:
                return None
            user_key = f"{user_prefix}{user_id}"
            current_hash = await self.get(user_key)
            if current_hash != token_hash:
                return None
            await self.delete(token_key, user_key)
            return user_id

        raise NotImplementedError("Unsupported Lua script in FakeRedis")


def _derive_test_db_url() -> str:
    env_url = os.getenv("TEST_DATABASE_URL")
    if env_url:
        return env_url
    parsed = urlparse(settings.database_url)
    return urlunparse(parsed._replace(path="/dzshopi_test"))


TEST_DATABASE_URL = _derive_test_db_url()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    parsed = urlparse(TEST_DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://"))
    db_name = parsed.path.lstrip("/")
    admin_url = urlunparse(parsed._replace(path="/postgres"))

    conn = await asyncpg.connect(admin_url, timeout=5)
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", db_name)
        if not exists:
            await conn.execute(f'CREATE DATABASE "{db_name}"')
    finally:
        await conn.close()

    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool, echo=False)
    async with engine.begin() as db_conn:
        await db_conn.run_sync(Base.metadata.drop_all)
        await db_conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as db_conn:
        await db_conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture(scope="session")
def test_sessionmaker(test_engine):
    return async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def mock_email_service() -> AsyncMock:
    service = AsyncMock()
    service.send_password_reset_email = AsyncMock(return_value=None)
    return service


@pytest.fixture
def mock_storage() -> AsyncMock:
    storage = AsyncMock()
    storage.upload = AsyncMock(return_value=("https://cdn.example.com/img.png", "file_123"))
    storage.delete = AsyncMock(return_value=None)
    return storage


@pytest_asyncio.fixture
async def db_session(test_sessionmaker) -> AsyncGenerator[AsyncSession, None]:
    async with test_sessionmaker() as session:
        yield session

    table_names = [table.name for table in Base.metadata.sorted_tables]
    if table_names:
        async with test_sessionmaker() as cleanup_session:
            await cleanup_session.execute(
                text(f"TRUNCATE TABLE {', '.join(table_names)} RESTART IDENTITY CASCADE")
            )
            await cleanup_session.commit()


@pytest_asyncio.fixture
async def client(
    db_session: AsyncSession,
    test_sessionmaker,
    fake_redis: FakeRedis,
    mock_email_service: AsyncMock,
    mock_storage: AsyncMock,
) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with test_sessionmaker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = lambda: fake_redis
    app.dependency_overrides[get_email_service] = lambda: mock_email_service
    app.dependency_overrides[get_storage] = lambda: mock_storage

    with patch("app.modules.auth.dependencies.redis_client", fake_redis):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as ac:
            yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def make_user(db_session: AsyncSession):
    async def _make_user(
        email: str = "user@example.com",
        password: str = "StrongPass123!",
        first_name: str = "Alice",
        last_name: str = "Smith",
        is_admin: bool = False,
        is_active: bool = True,
        with_cart: bool = True,
    ) -> User:
        user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password_hash=get_password_hash(password),
            is_admin=is_admin,
            is_active=is_active,
        )
        db_session.add(user)
        await db_session.flush()
        if with_cart:
            db_session.add(Cart(user_id=user.id))
        await db_session.commit()
        await db_session.refresh(user)
        return user

    return _make_user


@pytest.fixture
def auth_headers():
    def _headers(user: User) -> dict[str, str]:
        token = create_access_token(subject=str(user.id))
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture
def make_category(db_session: AsyncSession):
    async def _make_category(
        name: str = "Electronics",
        description: str | None = "Electronic items",
        is_active: bool = True,
    ) -> Category:
        category = Category(name=name, description=description, is_active=is_active)
        db_session.add(category)
        await db_session.commit()
        await db_session.refresh(category)
        return category

    return _make_category


@pytest.fixture
def make_product(db_session: AsyncSession):
    async def _make_product(
        category_id: int,
        name: str = "Phone",
        description: str | None = "A smart phone",
        is_active: bool = True,
    ) -> Product:
        product = Product(
            category_id=category_id,
            name=name,
            description=description,
            is_active=is_active,
        )
        db_session.add(product)
        await db_session.commit()
        await db_session.refresh(product)
        return product

    return _make_product


@pytest.fixture
def make_variant(db_session: AsyncSession):
    async def _make_variant(
        product_id: int,
        sku: str = "SKU-001",
        price: Decimal = Decimal("1000.00"),
        stock_quantity: int = 10,
        attributes: dict | None = None,
        is_active: bool = True,
    ) -> ProductVariant:
        variant = ProductVariant(
            product_id=product_id,
            sku=sku,
            price=price,
            stock_quantity=stock_quantity,
            attributes=attributes if attributes is not None else {"color": "black"},
            is_active=is_active,
        )
        db_session.add(variant)
        await db_session.commit()
        await db_session.refresh(variant)
        return variant

    return _make_variant
