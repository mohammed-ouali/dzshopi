from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.categories.service import CategoryService


def get_category_service(
    session: AsyncSession = Depends(get_db),
) -> CategoryService:
    return CategoryService(session)


