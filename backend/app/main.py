from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

import app.core.models
from app.api.router import api_router
from app.core.config import settings
from app.core.database import engine
from app.core.exception_handlers import (
    ProblemDetails,
    domain_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.exceptions import DomainException
from app.core.logging import setup_logging
from app.core.redis import redis_client
from app.middlewares.logging import RequestLoggingMiddleware

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await redis_client.ping()
        yield
    finally:
        await redis_client.aclose()


app = FastAPI(
    title=f"{settings.app_name} API",
    description=(
        "The DzShopi API provides the HTTP interface to the DzShopi e-commerce "
        "platform. It exposes endpoints for product catalog browsing, category "
        "management, shopping carts, order placement and tracking, customer "
        "accounts, and product reviews. The API is designed around a guest-first "
        "shopping experience, with authentication required only for "
        "customer-specific features."
    ),
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)


@app.get(
    "/health/live",
    summary="Liveness check",
    description="Verify that the API application is running.",
    tags=["Health"],
)
async def check_health():
    return {"status": "healthy"}


@app.get(
    "/health/ready",
    summary="Readiness check",
    description="Check whether the API can connect to its database and Redis.",
    tags=["Health"],
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ProblemDetails},
    },
)
async def check_readiness():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        await redis_client.ping()
    except Exception:
        problem = ProblemDetails(
            type="about:blank",
            title="Service Unavailable",
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service is not ready.",
            instance="/health/ready",
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=jsonable_encoder(problem),
            media_type="application/problem+json",
        )

    return {"status": "ready"}


app.add_middleware(RequestLoggingMiddleware)

app.add_exception_handler(DomainException, domain_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router, prefix="/api")
