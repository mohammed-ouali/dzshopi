from fastapi import HTTPException, Request, Depends, status
from collections.abc import Awaitable, Callable
from redis.asyncio import Redis

from app.core.redis import get_redis


RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

return current
"""


class RateLimiter:
    def __init__(
        self,
        redis: Redis,
        limit: int,
        window: int,
        identifier: str,
    ) -> None:
        self.redis = redis
        self.limit = limit
        self.window = window
        self.identifier = identifier

    async def __call__(self, request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"

        key = f"rate_limit:{self.identifier}:{client_ip}"

        current = await self.redis.eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            self.window,
        )

        if current > self.limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(self.window)},
            )


def create_rate_limiter(
        limit: int,
        window: int,
        identifier: str
)-> Callable[..., Awaitable[None]]:
    async def dependency(
            request: Request,
            redis: Redis = Depends(get_redis)
    ) -> None:
        limiter = RateLimiter(
            redis=redis,
            limit=limit,
            window=window,
            identifier=identifier
        )

        await limiter(request)
    return dependency