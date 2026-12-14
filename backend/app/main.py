import logging
import traceback
from time import perf_counter

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.requests import Request
from starlette.responses import Response

from app.api.errors import register_error_handlers
from app.api.routes.accounts import router as accounts_router
from app.api.routes.assistant import router as assistant_router
from app.api.routes.bills import router as bills_router
from app.api.routes.customers import router as customers_router
from app.api.routes.documents import router as documents_router
from app.api.routes.finance import router as finance_router
from app.api.routes.health import router as health_router
from app.api.routes.oidc import router as oidc_router
from app.api.routes.retrieval import router as retrieval_router
from app.core.logging_config import configure_logging
from app.core.request_limits import limit_api_requests, request_limits_lifespan
from app.customers import config as customer_config

configure_logging()
logger = logging.getLogger("myprivateai.http")

app = FastAPI(title="MyPrivateAI API", version="0.1.0", lifespan=request_limits_lifespan)
register_error_handlers(app)

customer_config.validate_configuration()
if customer_config.oidc_enabled():
    from starlette.middleware.sessions import SessionMiddleware

    app.add_middleware(
        SessionMiddleware, secret_key=customer_config.OIDC_STATE_SECRET,
        session_cookie="myprivateai_oidc", max_age=600, same_site="lax",
        https_only=customer_config.SECURE_COOKIES, path="/api/auth",
    )

app.include_router(customers_router, prefix="/api")
app.include_router(oidc_router, prefix="/api")
app.include_router(health_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(bills_router, prefix="/api")
app.include_router(finance_router, prefix="/api")
app.include_router(accounts_router, prefix="/api")
app.include_router(assistant_router, prefix="/api")
app.include_router(retrieval_router, prefix="/api")

app.middleware("http")(limit_api_requests)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(customer_config.allowed_origins()),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After"],
)


@app.middleware("http")
async def protect_customer_requests(request: Request, call_next) -> Response:
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
        origin = request.headers.get("origin")
        fetch_site = request.headers.get("sec-fetch-site")
        if (origin is not None and origin not in customer_config.allowed_origins()) or (
            origin is None and fetch_site not in {None, "same-origin"}
        ):
            return JSONResponse({"detail": "Request origin is not allowed."}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _log_request(request: Request, status_code: int, duration_ms: float) -> None:
    route = request.scope.get("route")
    path = getattr(route, "path", "unmatched")
    details = {
        "event": "http.error" if status_code >= 400 else "http.request",
        "method": request.method,
        "path": path,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
    }
    if status_code == 429:
        details["rate_limit_group"] = getattr(request.state, "rate_limit_group", None)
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
    except Exception as error:
        route = request.scope.get("route")
        frames = traceback.extract_tb(error.__traceback__)
        location = frames[-1] if frames else None
        logger.error(
            "unhandled_request_error",
            extra={
                "event": "http.unhandled_error",
                "method": request.method,
                "path": getattr(route, "path", "unmatched"),
                "status_code": 500,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "error_type": type(error).__name__,
                "error_location": (
                    f"{location.filename.rsplit('/', 1)[-1]}:{location.lineno}:{location.name}"
                    if location else "unknown"
                ),
            },
        )
        raise
    _log_request(request, response.status_code, (perf_counter() - started) * 1000)
    return response
