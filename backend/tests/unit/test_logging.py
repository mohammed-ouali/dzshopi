import logging
import uuid

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel

from app.core.exception_handlers import (
    domain_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.exceptions import DomainException, StorageError
from app.core.logging import setup_logging
from app.middlewares.logging import RequestLoggingMiddleware


class _SampleBody(BaseModel):
    count: int


def _create_test_app() -> FastAPI:
    test_app = FastAPI()
    test_app.add_middleware(RequestLoggingMiddleware)
    test_app.add_exception_handler(DomainException, domain_exception_handler)
    test_app.add_exception_handler(RequestValidationError, validation_exception_handler)
    test_app.add_exception_handler(Exception, unhandled_exception_handler)

    @test_app.get("/ok")
    async def ok():
        return {"status": "ok"}

    @test_app.get("/domain-400")
    async def domain_400():
        raise DomainException("Bad domain state")

    @test_app.get("/domain-502")
    async def domain_502():
        raise StorageError("Storage failed")

    @test_app.post("/validate")
    async def validate(body: _SampleBody):
        return body

    @test_app.get("/boom")
    async def boom():
        raise RuntimeError("Unexpected crash")

    return test_app


def test_setup_logging_third_party_levels():
    setup_logging(logging.INFO)

    assert logging.getLogger().level == logging.INFO
    assert logging.getLogger("uvicorn.access").level == logging.WARNING
    assert logging.getLogger("sqlalchemy.engine").level == logging.WARNING
    assert logging.getLogger("httpx").level == logging.WARNING
    assert logging.getLogger("httpcore").level == logging.WARNING
    assert logging.getLogger("uvicorn.error").level == logging.INFO


@pytest.mark.asyncio
async def test_middleware_assigns_uuid_and_logs_info(caplog):
    app = _create_test_app()
    transport = ASGITransport(app=app)

    with caplog.at_level(logging.INFO):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/ok")

    assert resp.status_code == 200
    request_id = resp.headers["X-Request-ID"]
    uuid.UUID(request_id)

    records = [r for r in caplog.records if request_id in r.message]
    assert len(records) == 1
    assert records[0].levelno == logging.INFO
    assert f"request_id={request_id}" in records[0].message
    assert "method=GET" in records[0].message
    assert "path=/ok" in records[0].message
    assert "status_code=200" in records[0].message


@pytest.mark.asyncio
async def test_middleware_reuses_incoming_request_id(caplog):
    app = _create_test_app()
    transport = ASGITransport(app=app)
    custom_id = str(uuid.uuid4())

    with caplog.at_level(logging.INFO):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/ok", headers={"X-Request-ID": custom_id})

    assert resp.headers["X-Request-ID"] == custom_id
    records = [r for r in caplog.records if custom_id in r.message]
    assert len(records) == 1


@pytest.mark.asyncio
async def test_domain_exception_4xx_logs_warning_once(caplog):
    app = _create_test_app()
    transport = ASGITransport(app=app)

    with caplog.at_level(logging.INFO):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/domain-400")

    assert resp.status_code == 400
    request_id = resp.headers["X-Request-ID"]
    records = [r for r in caplog.records if request_id in r.message]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "method=GET" in records[0].message
    assert "path=/domain-400" in records[0].message
    assert "status_code=400" in records[0].message
    assert "title=Domain Error" in records[0].message


@pytest.mark.asyncio
async def test_domain_exception_5xx_logs_error_once(caplog):
    app = _create_test_app()
    transport = ASGITransport(app=app)

    with caplog.at_level(logging.INFO):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/domain-502")

    assert resp.status_code == 502
    request_id = resp.headers["X-Request-ID"]
    records = [r for r in caplog.records if request_id in r.message]
    assert len(records) == 1
    assert records[0].levelno == logging.ERROR
    assert "status_code=502" in records[0].message
    assert "title=Storage Service Error" in records[0].message


@pytest.mark.asyncio
async def test_validation_exception_logs_warning_once(caplog):
    app = _create_test_app()
    transport = ASGITransport(app=app)

    with caplog.at_level(logging.INFO):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/validate", json={"count": "not-an-int"})

    assert resp.status_code == 422
    request_id = resp.headers["X-Request-ID"]
    records = [r for r in caplog.records if request_id in r.message]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "method=POST" in records[0].message
    assert "path=/validate" in records[0].message
    assert "status_code=422" in records[0].message
    assert "title=Validation Error" in records[0].message


@pytest.mark.asyncio
async def test_unhandled_exception_logs_error_with_traceback(caplog):
    app = _create_test_app()
    transport = ASGITransport(app=app, raise_app_exceptions=False)

    with caplog.at_level(logging.INFO):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/boom")

    assert resp.status_code == 500
    request_id = resp.headers["X-Request-ID"]
    records = [r for r in caplog.records if request_id in r.message]
    assert len(records) == 1
    assert records[0].levelno == logging.ERROR
    assert "method=GET" in records[0].message
    assert "path=/boom" in records[0].message
    assert "status_code=500" in records[0].message
    assert "title=Internal Server Error" in records[0].message
    assert records[0].exc_info is not None
