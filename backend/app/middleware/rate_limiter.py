"""Rate limiting middleware using SlowAPI."""

from fastapi import FastAPI, Request
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.utils.api_response import ApiResponse

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200/15minutes"],
    headers_enabled=True,
)


def register_rate_limiter(app: FastAPI) -> None:
    """Register SlowAPI limiter state, middleware, and 429 JSON error handler."""
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
        path = request.url.path
        if "/auth/login" in path or "/auth/register" in path:
            msg = "Too many authentication attempts. Please try again after 15 minutes."
        elif "/ai" in path or "/rag/chat/ask" in path or "/generate" in path:
            msg = "AI generation rate limit reached. Please wait a moment before trying again."
        else:
            msg = "Too many requests from this IP, please try again after 15 minutes"
        return ApiResponse.error(message=msg, status_code=429)
