from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.storage import ImageKitStorage, storage
from app.modules.products.service import ProductService


def get_storage() -> ImageKitStorage:
    return storage


def get_product_service(
    session: AsyncSession = Depends(get_db),
    storage_service: ImageKitStorage = Depends(get_storage),
) -> ProductService:
    return ProductService(
        session=session,
        storage=storage_service,
    )
