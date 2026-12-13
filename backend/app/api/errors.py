"""Report domain errors as JSON responses with the same shape as HTTPException."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.requests import Request

from app.core.errors import AppError


async def _app_error_response(_request: Request, error: AppError) -> JSONResponse:
    return JSONResponse({"detail": error.detail}, status_code=error.status_code)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_response)
