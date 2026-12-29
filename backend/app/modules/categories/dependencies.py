from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.cache import CacheService, get_cache_service
from app.modules.categories.service import CategoryService


def get_category_service(
    session: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache_service)
) -> CategoryService:
    return CategoryService(session=session, cache=cache)


