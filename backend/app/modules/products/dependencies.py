from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import CacheService, get_cache_service
from app.core.database import get_db
from app.core.storage import ImageKitStorage, storage
from app.modules.products.service import ProductService


def get_storage() -> ImageKitStorage:
    return storage


def get_product_service(
    session: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache_service),
    storage_service: ImageKitStorage = Depends(get_storage),
) -> ProductService:
    return ProductService(
        session=session,
        cache=cache,
        storage=storage_service,
    )
