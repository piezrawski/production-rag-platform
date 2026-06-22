import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app.api.routes.answers import router as answers_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.search import router as search_router
from app.core.config import get_settings
from app.core.logging import configure_logging, log_event
from app.core.request_context import request_id_context

configure_logging()

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name)


@app.middleware("http")
async def request_observability_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    token = request_id_context.set(request_id)
    started_at = perf_counter()

    try:
        response = await call_next(request)
        duration_ms = round((perf_counter() - started_at) * 1000, 2)

        response.headers["X-Request-ID"] = request_id

        log_event(
            logger,
            "http_request_completed",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        return response
    except Exception as exc:
        duration_ms = round((perf_counter() - started_at) * 1000, 2)

        log_event(
            logger,
            "http_request_failed",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            duration_ms=duration_ms,
            exception_type=type(exc).__name__,
        )

        raise
    finally:
        request_id_context.reset(token)


app.include_router(health_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(answers_router)

app.mount("/ui", StaticFiles(directory="frontend", html=True), name="frontend")
