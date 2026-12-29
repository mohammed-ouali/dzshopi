import json
import logging

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload, with_loader_criteria

from app.core.cache import CacheService
from app.core.storage import ImageKitStorage
from app.core.storage import storage as default_storage
from app.modules.categories.exceptions import CategoryNotFoundException
from app.modules.categories.models import Category
from app.modules.products.exceptions import (
    InvalidProductImageException,
    ProductImageNotFoundException,
    ProductImageTooLargeException,
    ProductInactiveException,
    ProductNotFoundException,
    ProductVariantNotFoundException,
    ProductVariantSKUAlreadyExistsException,
)
from app.modules.products.models import Product, ProductImage, ProductVariant
from app.modules.reviews.models import Review
from app.modules.products.schemas import (
    ProductCardResponse,
    ProductCreate,
    ProductUpdate,
    ProductVariantCreate,
    ProductVariantUpdate,
)

logger = logging.getLogger(__name__)

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MiB


def _is_supported_image_content(data: bytes) -> bool:
    if data.startswith(b"\xff\xd8\xff"):
        return True  # JPEG
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return True  # PNG
    if data.startswith((b"GIF87a", b"GIF89a")):
        return True  # GIF
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return True  # WebP
    return False


class ProductService:
    def __init__(
        self,
        session: AsyncSession,
        cache: CacheService,
        storage: ImageKitStorage | None = None,
    ) -> None:
        self.session = session
        self.cache = cache
        self.storage = storage or default_storage

    # Private lookup helpers

    async def _ensure_active_category(self, category_id: int) -> None:
        query = select(Category).where(Category.id == category_id)
        result = await self.session.execute(query)
        category = result.scalar_one_or_none()
        if category is None or not category.is_active:
            logger.warning("category_id=%s reason=category_not_found", category_id)
            raise CategoryNotFoundException()

    async def _get_product_by_id(
        self,
        product_id: int,
        load_relations: bool = False,
    ) -> Product | None:
        query = select(Product).where(Product.id == product_id)
        if load_relations:
            query = query.options(
                selectinload(Product.variants),
                selectinload(Product.images),
                joinedload(Product.category),
            )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_variant_by_id(
        self,
        product_id: int,
        variant_id: int,
    ) -> ProductVariant | None:
        query = select(ProductVariant).where(
            ProductVariant.id == variant_id,
            ProductVariant.product_id == product_id,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_variant_by_sku(self, sku: str) -> ProductVariant | None:
        query = select(ProductVariant).where(ProductVariant.sku == sku)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def _get_image_by_id(
        self,
        product_id: int,
        image_id: int,
    ) -> ProductImage | None:
        query = select(ProductImage).where(
            ProductImage.id == image_id,
            ProductImage.product_id == product_id,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    # Products

    async def get_product(self, product_id: int) -> Product:
        product = await self._get_product_by_id(
            product_id,
            load_relations=True,
        )
        if product is None :
            logger.warning("product_id=%s reason=product_not_found", product_id)
            raise ProductNotFoundException()
        return product

    async def get_all_products(
        self,
        page: int = 1,
        limit: int = 10,
        q: str | None = None,
        category_id: int | None = None,
        sort_by: str | None = None,
        order: str | None = None,
        is_active: bool | None = True,
    ) -> tuple[list[Product], int]:
        query = select(Product)
        count_query = select(func.count()).select_from(Product)

        filters = []
        if is_active is not None:
            filters.append(Product.is_active == is_active)
        if category_id is not None:
            filters.append(Product.category_id == category_id)
        if q:
            pattern = f"%{q.strip()}%"
            filters.append(
                or_(
                    Product.name.ilike(pattern),
                    Product.description.ilike(pattern),
                )
            )

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        sort_columns = {
            "id": Product.id,
            "name": Product.name,
            "created_at": Product.created_at,
            "updated_at": Product.updated_at,
        }
        sort_col = sort_columns.get(sort_by or "id", Product.id)
        if (order or "asc").lower() == "desc":
            query = query.order_by(sort_col.desc())
        else:
            query = query.order_by(sort_col.asc())

        query = query.options(selectinload(Product.images)).offset((page - 1) * limit).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all()), total

    # Product Cards

    def create_product_card(self, product: Product) -> ProductCardResponse:
        sorted_images = sorted(
            product.images,
            key=lambda img: (img.position, img.id),
        )
        sorted_variants = sorted(
            product.variants,
            key=lambda variant: variant.id,
        )
        return ProductCardResponse(
            id=product.id,
            name=product.name,
            description=product.description,
            category_id=product.category_id,
            image_urls=[img.image_url for img in sorted_images],
            variant_stock_quantities=[variant.stock_quantity for variant in sorted_variants],
            variant_prices=[variant.price for variant in sorted_variants],
            variant_attributes=[variant.attributes for variant in sorted_variants],
        )

    async def get_product_card(self, product_id: int) -> ProductCardResponse:
        cache_key = f"product_cards:{product_id}"

        cached = await self.cache.get(cache_key)

        if cached is not None:
            try:
                return ProductCardResponse.model_validate_json(cached)
            except (ValueError, TypeError):
                logger.exception(
                    "Invalid product card cache data product_id=%s",
                    product_id,
                )

        query = (
            select(Product)
            .where(Product.id == product_id)
            .options(
                selectinload(Product.images),
                selectinload(Product.variants),
                with_loader_criteria(
                ProductVariant,
                ProductVariant.is_active.is_(True),
            ),
            )
        )
        result = await self.session.execute(query)
        product = result.scalar_one_or_none()
        if product is None or not product.is_active:
            logger.warning("product_id=%s reason=product_not_found", product_id)
            raise ProductNotFoundException()
        card = self.create_product_card(product)

        await self.cache.set(
            key=cache_key,
            value=card.model_dump_json(),
        )

        return card

    async def get_product_cards(
        self,
        page: int = 1,
        limit: int = 10,
        q: str | None = None,
        category_id: int | None = None,
        sort_by: str | None = None,
        order: str | None = None,
    ) -> tuple[list[ProductCardResponse], int]:
        params_key = json.dumps(
            {
                "page": page,
                "limit": limit,
                "q": q.strip().lower() if q and q.strip() else None,
                "category_id": category_id,
                "sort_by": sort_by or "id",
                "order": (order or "asc").lower(),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        cache_key = f"product_cards:list:{params_key}"

        cached = await self.cache.get(cache_key)

        if cached is not None:
            try:
                data = json.loads(cached)
                items = [
                    ProductCardResponse.model_validate(item)
                    for item in data["items"]
                ]
                total = int(data["total"])
                return items, total
            except (ValueError, TypeError, KeyError):
                logger.exception("Invalid product cards cache data")

        query = select(Product)
        count_query = select(func.count()).select_from(Product)

        filters = []
        filters.append(Product.is_active.is_(True))
        if category_id is not None:
            filters.append(Product.category_id == category_id)
        if q:
            pattern = f"%{q.strip()}%"
            filters.append(
                or_(
                    Product.name.ilike(pattern),
                    Product.description.ilike(pattern),
                )
            )

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        sort_columns = {
            "id": Product.id,
            "name": Product.name,
            "created_at": Product.created_at,
            "updated_at": Product.updated_at,
        }
        sort_col = sort_columns.get(sort_by or "id", Product.id)
        if (order or "asc").lower() == "desc":
            query = query.order_by(sort_col.desc())
        else:
            query = query.order_by(sort_col.asc())

        query = (
            query.options(
                selectinload(Product.images),
                selectinload(Product.variants),
                with_loader_criteria(
                ProductVariant,
                ProductVariant.is_active.is_(True),
            ),
            )
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self.session.execute(query)
        products = list(result.scalars().all())
        items = [self.create_product_card(product) for product in products]

        await self.cache.set(
            key=cache_key,
            value=json.dumps(
                {
                    "items": [item.model_dump(mode="json") for item in items],
                    "total": total,
                }
            ),
        )

        return items, total

    async def create_product(self, data: ProductCreate) -> Product:
        await self._ensure_active_category(data.category_id)
        try:
            product = Product(
                name=data.name,
                category_id=data.category_id,
                description=data.description,
                is_active=data.is_active,
            )
            self.session.add(product)
            await self.session.commit()
            await self.session.refresh(product)
            await self.cache.invalidate_product_cards()
            logger.info("product_id=%s reason=product_created", product.id)
            return product
        except Exception:
            await self.session.rollback()
            logger.exception("name=%s reason=product_creation_failed", data.name)
            raise

    async def update_product(
        self,
        product_id: int,
        data: ProductUpdate,
    ) -> Product:
        product = await self.get_product(product_id)
        update_data = data.model_dump(exclude_unset=True)

        if "category_id" in update_data and update_data["category_id"] != product.category_id:
            await self._ensure_active_category(update_data["category_id"])

        try:
            for field, value in update_data.items():
                setattr(product, field, value)

            await self.session.commit()
            await self.session.refresh(product)
            await self.cache.invalidate_product_cards()
            logger.info("product_id=%s reason=product_updated", product_id)
            return product
        except Exception:
            await self.session.rollback()
            logger.exception("product_id=%s reason=product_update_failed", product_id)
            raise

    async def deactivate_product(self, product_id: int) -> None:
        product = await self._get_product_by_id(product_id)
        if product is None:
            logger.warning("product_id=%s reason=product_not_found", product_id)
            raise ProductNotFoundException()

        if not product.is_active:
            logger.info("product_id=%s reason=product_already_inactive", product_id)
            return

        try:
            product.is_active = False

            await self.session.execute(
                update(ProductVariant)
                .where(ProductVariant.product_id == product_id)
                .values(is_active=False)
            )

            await self.session.execute(
                update(Review)
                .where(Review.product_id == product_id)
                .values(is_active=False)
            )

            await self.session.commit()
            await self.cache.invalidate_product_cards()
            logger.info("product_id=%s reason=product_deactivated", product_id)
        except Exception:
            await self.session.rollback()
            logger.exception("product_id=%s reason=product_deactivation_failed", product_id)
            raise

    async def activate_product(self, product_id: int) -> None:
        product = await self._get_product_by_id(product_id)
        if product is None:
            logger.warning("product_id=%s reason=product_not_found", product_id)
            raise ProductNotFoundException()

        await self._ensure_active_category(product.category_id)

        if product.is_active:
            logger.info("product_id=%s reason=product_already_active", product_id)
            return

        try:
            product.is_active = True

            await self.session.execute(
                update(Review)
                .where(Review.product_id == product_id)
                .values(is_active=True)
            )

            await self.session.commit()
            await self.cache.invalidate_product_cards()
            logger.info("product_id=%s reason=product_activated", product_id)
        except Exception:
            await self.session.rollback()
            logger.exception("product_id=%s reason=product_activation_failed", product_id)
            raise

    # Variants

    async def list_variants(
        self,
        product_id: int,
        page: int = 1,
        limit: int = 10,
        is_active: bool | None = True,
    ) -> tuple[list[ProductVariant], int]:
        await self.get_product(product_id)
        filters = [ProductVariant.product_id == product_id]
        if is_active is not None:
            filters.append(ProductVariant.is_active == is_active)

        count_query = select(func.count()).select_from(ProductVariant).where(*filters)
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        query = (
            select(ProductVariant)
            .where(*filters)
            .order_by(ProductVariant.id)
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all()), total

    async def get_variant(
        self,
        product_id: int,
        variant_id: int,
    ) -> ProductVariant:
        await self.get_product(product_id)
        variant = await self._get_variant_by_id(product_id, variant_id)
        if variant is None :
            logger.warning(
                "product_id=%s variant_id=%s reason=product_variant_not_found",
                product_id,
                variant_id,
            )
            raise ProductVariantNotFoundException()
        return variant

    async def create_variant(
        self,
        product_id: int,
        data: ProductVariantCreate,
    ) -> ProductVariant:
        product = await self.get_product(product_id)
        if data.is_active and not product.is_active:
            logger.warning(
                "product_id=%s reason=cannot_create_active_variant_for_inactive_product",
                product_id,
            )
            raise ProductInactiveException(
                "Cannot create an active variant while its parent product is inactive."
            )

        existing = await self._get_variant_by_sku(data.sku)
        if existing is not None:
            logger.warning(
                "product_id=%s sku=%s reason=product_variant_sku_already_exists",
                product_id,
                data.sku,
            )
            raise ProductVariantSKUAlreadyExistsException()

        try:
            variant = ProductVariant(
                product_id=product_id,
                sku=data.sku,
                price=data.price,
                stock_quantity=data.stock_quantity,
                attributes=data.attributes,
                is_active=data.is_active,
            )
            self.session.add(variant)
            await self.session.commit()
            await self.session.refresh(variant)
            await self.cache.invalidate_product_cards()
            logger.info(
                "product_id=%s variant_id=%s reason=product_variant_created",
                product_id,
                variant.id,
            )
            return variant
        except Exception:
            await self.session.rollback()
            logger.exception(
                "product_id=%s sku=%s reason=product_variant_creation_failed",
                product_id,
                data.sku,
            )
            raise

    async def update_variant(
        self,
        product_id: int,
        variant_id: int,
        data: ProductVariantUpdate,
    ) -> ProductVariant:
        product = await self.get_product(product_id)
        variant = await self._get_variant_by_id(product_id, variant_id)
        if variant is None:
            logger.warning(
                "product_id=%s variant_id=%s reason=product_variant_not_found",
                product_id,
                variant_id,
            )
            raise ProductVariantNotFoundException()

        update_data = data.model_dump(exclude_unset=True)

        if "sku" in update_data and update_data["sku"] != variant.sku:
            existing = await self._get_variant_by_sku(update_data["sku"])
            if existing is not None:
                logger.warning(
                    "product_id=%s variant_id=%s sku=%s reason=product_variant_sku_already_exists",
                    product_id,
                    variant_id,
                    update_data["sku"],
                )
                raise ProductVariantSKUAlreadyExistsException()

        try:
            for field, value in update_data.items():
                setattr(variant, field, value)

            await self.session.commit()
            await self.session.refresh(variant)
            await self.cache.invalidate_product_cards()
            logger.info(
                "product_id=%s variant_id=%s reason=product_variant_updated",
                product_id,
                variant_id,
            )
            return variant
        except Exception:
            await self.session.rollback()
            logger.exception(
                "product_id=%s variant_id=%s reason=product_variant_update_failed",
                product_id,
                variant_id,
            )
            raise

    async def deactivate_variant(self, product_id: int, variant_id: int) -> None:
        product = await self._get_product_by_id(product_id)
        if product is None:
            logger.warning("product_id=%s reason=product_not_found", product_id)
            raise ProductNotFoundException()

        variant = await self._get_variant_by_id(product_id, variant_id)
        if variant is None:
            logger.warning(
                "product_id=%s variant_id=%s reason=product_variant_not_found",
                product_id,
                variant_id,
            )
            raise ProductVariantNotFoundException()

        if not variant.is_active:
            logger.info(
                "product_id=%s variant_id=%s reason=product_variant_already_inactive",
                product_id,
                variant_id,
            )
            return

        try:
            variant.is_active = False
            await self.session.commit()
            await self.cache.invalidate_product_cards()
            logger.info(
                "product_id=%s variant_id=%s reason=product_variant_deactivated",
                product_id,
                variant_id,
            )
        except Exception:
            await self.session.rollback()
            logger.exception(
                "product_id=%s variant_id=%s reason=product_variant_deactivation_failed",
                product_id,
                variant_id,
            )
            raise

    async def activate_variant(self, product_id: int, variant_id: int) -> None:
        product = await self.get_product(product_id)

        variant = await self._get_variant_by_id(product_id, variant_id)
        if variant is None:
            logger.warning(
                "product_id=%s variant_id=%s reason=product_variant_not_found",
                product_id,
                variant_id,
            )
            raise ProductVariantNotFoundException()

        if not product.is_active:
            logger.warning(
                "product_id=%s variant_id=%s reason=cannot_activate_variant_for_inactive_product",
                product_id,
                variant_id,
            )
            raise ProductInactiveException(
                "Cannot activate a variant while its parent product is inactive."
            )

        if variant.is_active:
            logger.info(
                "product_id=%s variant_id=%s reason=product_variant_already_active",
                product_id,
                variant_id,
            )
            return

        try:
            variant.is_active = True
            await self.session.commit()
            await self.cache.invalidate_product_cards()
            logger.info(
                "product_id=%s variant_id=%s reason=product_variant_activated",
                product_id,
                variant_id,
            )
        except Exception:
            await self.session.rollback()
            logger.exception(
                "product_id=%s variant_id=%s reason=product_variant_activation_failed",
                product_id,
                variant_id,
            )
            raise

    # Images

    async def list_images(self, product_id: int) -> list[ProductImage]:
        await self.get_product(product_id)
        query = (
            select(ProductImage)
            .where(ProductImage.product_id == product_id)
            .order_by(ProductImage.position, ProductImage.id)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def upload_image(
        self,
        product_id: int,
        file: bytes,
        file_name: str,
        folder: str = "/products",
        alt_text: str | None = None,
        position: int = 0,
    ) -> ProductImage:
        await self.get_product(product_id)

        if not file:
            logger.warning("product_id=%s reason=empty_image_file", product_id)
            raise InvalidProductImageException("Uploaded image file cannot be empty.")

        if len(file) > MAX_IMAGE_SIZE_BYTES:
            logger.warning(
                "product_id=%s size=%s max_size=%s reason=product_image_too_large",
                product_id,
                len(file),
                MAX_IMAGE_SIZE_BYTES,
            )
            raise ProductImageTooLargeException(
                f"Uploaded image exceeds the maximum allowed size of {MAX_IMAGE_SIZE_BYTES} bytes."
            )

        if not _is_supported_image_content(file):
            logger.warning(
                "product_id=%s file_name=%s reason=unsupported_image_content",
                product_id,
                file_name,
            )
            raise InvalidProductImageException(
                "Unsupported or invalid image format. Allowed formats: JPEG, PNG, GIF, WebP."
            )

        # 1. External upload first
        image_url, file_id = await self.storage.upload(
            file=file,
            file_name=file_name,
            folder=folder,
        )

        try:
            # 2. Database transaction
            image = ProductImage(
                product_id=product_id,
                image_url=image_url,
                imagekit_file_id=file_id,
                alt_text=alt_text,
                position=position,
            )
            self.session.add(image)
            await self.session.commit()
            await self.session.refresh(image)
            await self.cache.invalidate_product_cards()
            logger.info(
                "product_id=%s image_id=%s reason=product_image_uploaded",
                product_id,
                image.id,
            )
            return image
        except Exception:
            # 3. DB rolls back, and we explicitly clean up the external service
            await self.session.rollback()
            try:
                await self.storage.delete(file_id)  # Compensating action
            except Exception as cleanup_exc:
                logger.error(
                    "Failed to delete orphaned ImageKit file %s after DB error: %s",
                    file_id,
                    cleanup_exc,
                )
            raise


    async def delete_image(self, product_id: int, image_id: int) -> None:
        await self.get_product(product_id)
        image = await self._get_image_by_id(product_id, image_id)
        if image is None:
            logger.warning(
                "product_id=%s image_id=%s reason=product_image_not_found",
                product_id,
                image_id,
            )
            raise ProductImageNotFoundException()

        file_id = image.imagekit_file_id

        try:
            await self.session.delete(image)
            await self.session.commit()
            await self.cache.invalidate_product_cards()
            logger.info(
                "product_id=%s image_id=%s reason=product_image_deleted",
                product_id,
                image_id,
            )
        except Exception:
            await self.session.rollback()
            logger.warning(
                "product_id=%s image_id=%s reason=product_image_deletion_failed",
                product_id,
                image_id,
            )
            raise

        if file_id and self.storage:
            try:
                await self.storage.delete(file_id)
            except Exception as exc:
                logger.error(
                    "Failed to delete image %s with file_id %s from ImageKit storage: %s",
                    image_id,
                    file_id,
                    exc,
                )
