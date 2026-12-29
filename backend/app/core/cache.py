import logging
from fastapi import Depends

from redis.asyncio import Redis
from app.core.redis import get_redis

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def get(self, key: str) -> str | None:
        try:
            return await self.redis.get(key)
        except Exception:
            logger.exception("Redis cache GET failed")
            return None

    async def set(
        self,
        key: str,
        value: str,
        ttl: int = 60,
    ) -> None:
        try:
            await self.redis.set(
                key,
                value,
                ex=ttl,
            )
        except Exception:
            logger.exception("Redis cache SET failed")

    async def invalidate_product_cards(self) -> None:
        try:
            async for key in self.redis.scan_iter(
                match="product_cards:*",
                count=100,
            ):
                await self.redis.unlink(key)

        except Exception:
            logger.exception(
                "Redis product cards invalidation failed"
            )

    async def invalidate_categories(self) -> None:
        try:
            async for key in self.redis.scan_iter(
                match="categories:*",
                count=100,
            ):
                await self.redis.unlink(key)
    
        except Exception:
            logger.exception(
                "Redis categories cache invalidation failed"
            )


def get_cache_service(
    redis: Redis = Depends(get_redis),
) -> CacheService:
    return CacheService(redis)