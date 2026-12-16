"""Centralized exception handling middleware for FastAPI."""

import logging
import traceback
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pymongo.errors import DuplicateKeyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config.settings import settings
from app.utils.api_response import ApiResponse
from app.utils.exceptions import ApiError

logger = logging.getLogger("studynest.errors")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach centralized exception handlers matching StudyNest ApiResponse format."""

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError):
        logger.warning("[ApiError] %s %s: %s", request.method, request.url.path, exc.message)
        return ApiResponse.error(
            message=exc.message,
            status_code=exc.status_code,
            errors=exc.errors,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        details = exc.errors()
        messages = []
        for item in details:
            loc = ".".join(str(part) for part in item.get("loc", []) if part != "body")
            msg = item.get("msg", "Invalid value")
            messages.append(f"{loc}: {msg}" if loc else msg)
        combined = ", ".join(messages) or "Validation error."
        logger.warning("[ValidationError] %s %s: %s", request.method, request.url.path, combined)
        return ApiResponse.error(
            message=combined,
            status_code=400,
            errors=details,
        )

    @app.exception_handler(DuplicateKeyError)
    async def duplicate_key_handler(request: Request, exc: DuplicateKeyError):
        details = getattr(exc, "details", None) or {}
        key_value = details.get("keyValue", {})
        field = next(iter(key_value.keys()), "field")
        message = f"Duplicate value for {field}. Please use another value."
        return ApiResponse.error(message=message, status_code=409)

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404 and exc.detail == "Not Found":
            message = f"Endpoint {request.url.path} not found on StudyNest AI backend."
        else:
            message = str(exc.detail) if exc.detail else "HTTP error"
        return ApiResponse.error(message=message, status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error("[UnhandledError] %s %s: %s", request.method, request.url.path, exc, exc_info=True)
        errors = None
        if not settings.is_production:
            errors = {"stack": traceback.format_exc()}
        return ApiResponse.error(
            message=str(exc) or "Internal Server Error",
            status_code=500,
            errors=errors,
        )
