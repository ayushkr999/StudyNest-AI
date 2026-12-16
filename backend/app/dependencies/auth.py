"""FastAPI authentication dependencies for HTTP routes and WebSockets."""

from typing import Any
from fastapi import Request

from app.repositories.user_repository import user_repository
from app.services.auth_service import decode_token
from app.utils.exceptions import ApiError


async def authenticate_token(token: str) -> dict[str, Any]:
    """Validate a JWT string and load the corresponding user from MongoDB."""
    decoded = decode_token(token)
    user_id = decoded.get("id") or decoded.get("sub")
    if not user_id:
        raise ApiError(401, "Invalid or expired session. Please log in again.")

    user = await user_repository.find_by_id(str(user_id), include_password=False)
    if not user:
        raise ApiError(401, "User account no longer exists.")

    user["_id"] = str(user["_id"])
    user["id"] = user["_id"]
    return user


def extract_token_from_request(request: Request) -> str | None:
    """Extract JWT from HTTP-only `token` cookie first, then `Authorization: Bearer`."""
    cookie_token = request.cookies.get("token")
    if cookie_token:
        return cookie_token

    auth_header = request.headers.get("authorization") or ""
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()

    return None


async def get_current_user(request: Request) -> dict[str, Any]:
    """FastAPI dependency enforcing authenticated user session."""
    token = extract_token_from_request(request)
    if not token:
        raise ApiError(401, "Authentication required. Please log in.")
    return await authenticate_token(token)
