import logging
from time import perf_counter

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.api.routes.health import router as health_router
from app.api.routes.documents import router as documents_router
from app.api.routes.retrieval import router as retrieval_router
from app.core.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("myprivateai.http")

app = FastAPI(title="MyPrivateAI API", version="0.1.0")

# Vite development origin only. The production UI will be served from the local app.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(health_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(retrieval_router, prefix="/api")


def _log_request(request: Request, status_code: int, duration_ms: float) -> None:
    route = request.scope.get("route")
    path = getattr(route, "path", "unmatched")
    details = {
        "method": request.method,
        "path": path,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
    }
    if status_code >= 500:
        logger.error("http_request", extra=details)
    elif status_code >= 400:
        logger.warning("http_request", extra=details)
    else:
        logger.info("http_request", extra=details)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next) -> Response:
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        _log_request(request, 500, (perf_counter() - started) * 1000)
        raise
    _log_request(request, response.status_code, (perf_counter() - started) * 1000)
    return response
