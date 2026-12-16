from contextlib import asynccontextmanager
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from limits import RateLimitItemPerMinute
from slowapi import Limiter
from starlette.concurrency import run_in_threadpool

from app.customers.sessions import current_session

WINDOW_SECONDS = 60


@dataclass(frozen=True)
class Policy:
    requests: int
    per_customer: int = 0
    concurrent: int = 0


POLICIES = {
    "auth": Policy(30),
    "upload": Policy(18, per_customer=6, concurrent=2),
    "processing": Policy(30, per_customer=10, concurrent=2),
    "general": Policy(300),
}

AUTH_ROUTES = {
    ("POST", "/api/auth/guest"), ("POST", "/api/auth/login"), ("GET", "/api/auth/callback"),
}
PROCESSING_PATHS = {"/api/search", "/api/rag/query", "/api/autofill/suggest", "/api/assistant/messages"}


def _groups(method: str, path: str) -> tuple[str, ...]:
    path = path.rstrip("/")
    if not path.startswith("/api/") or method == "OPTIONS":
        return ()
    if method == "GET" and path in {"/api/health", "/api/ready"}:
        return ()
    if (method, path) in AUTH_ROUTES:
        return ("auth",)
    if method == "POST":
        if path == "/api/documents":
            return ("upload",)
        if path == "/api/documents/analyze":
            return "upload", "processing"
        segments = path.split("/")
        document_action = (
            len(segments) == 5 and segments[2] == "documents" and segments[4] in {"analyze", "index"}
        )
        if path in PROCESSING_PATHS or document_action:
            return ("processing",)
    return ("general",)


class RequestLimits:
    def __init__(self) -> None:
        self._rate_limiter = Limiter(
            key_func=lambda: "shared",
            storage_uri="memory://",
            strategy="fixed-window",
            config_filename=str(Path(__file__).with_name("slowapi.conf")),
        ).limiter
        self._lock = Lock()
        self._active: dict[str, int] = {}

    def _consume(self, groups: tuple[str, ...], customer_id: str | None = None) -> tuple[str, int] | None:
        now = monotonic()
        window = int(now // WINDOW_SECONDS)
        # Include the window in the key to keep resets aligned across budgets.
        subject = ("customer", customer_id) if customer_id else ("shared",)
        budgets = []
        for group in groups:
            policy = POLICIES[group]
            maximum = policy.per_customer if customer_id else policy.requests
            if maximum:
                rate = RateLimitItemPerMinute(maximum)
                key = (str(window), group, *subject)
                if not self._rate_limiter.test(rate, *key):
                    return group, ceil((window + 1) * WINDOW_SECONDS - now)
                budgets.append((rate, key))
        for rate, key in budgets:
            self._rate_limiter.hit(rate, *key)
        return None

    def reserve(self, groups: tuple[str, ...]) -> tuple[str, int] | None:
        with self._lock:
            # Count attempts that reach a busy service against its shared limit as well.
            rejection = self._consume(groups)
            if rejection:
                return rejection
            for group in groups:
                maximum = POLICIES[group].concurrent
                if maximum and self._active.get(group, 0) >= maximum:
                    return group, 1
            for group in groups:
                if POLICIES[group].concurrent:
                    self._active[group] = self._active.get(group, 0) + 1
        return None

    def check_customer(self, groups: tuple[str, ...], customer_id: str) -> tuple[str, int] | None:
        with self._lock:
            return self._consume(groups, customer_id)

    def release(self, groups: tuple[str, ...]) -> None:
        with self._lock:
            for group in groups:
                if POLICIES[group].concurrent:
                    self._active[group] -= 1


@asynccontextmanager
async def request_limits_lifespan(app: FastAPI):
    app.state.request_limits = RequestLimits()
    yield


def _rejected(request: Request, rejection: tuple[str, int]) -> JSONResponse:
    group, retry_after = rejection
    request.state.rate_limit_group = group
    return JSONResponse(
        {"detail": "Too many requests. Try again shortly."},
        status_code=429, headers={"Retry-After": str(retry_after)},
    )


async def limit_api_requests(request: Request, call_next):
    groups = _groups(request.method, request.url.path)
    if not groups:
        return await call_next(request)
    limits: RequestLimits = request.app.state.request_limits
    rejection = limits.reserve(groups)
    if rejection:
        return _rejected(request, rejection)
    try:
        if any(POLICIES[group].per_customer for group in groups):
            session = await run_in_threadpool(current_session, request)
            if session and session.customer_id:
                rejection = limits.check_customer(groups, session.customer_id)
                if rejection:
                    return _rejected(request, rejection)
        return await call_next(request)
    finally:
        limits.release(groups)
