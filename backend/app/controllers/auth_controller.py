"""Controller for authentication endpoints."""

from fastapi.responses import JSONResponse

from app.schemas.auth_schema import LoginRequest, RegisterRequest
from app.services import auth_service
from app.utils.api_response import ApiResponse


async def register(payload: RegisterRequest) -> JSONResponse:
    """Handle user registration and issue HTTP-only JWT cookie."""
    result = await auth_service.register_user(payload)
    response = ApiResponse.created(result["user"], "Registration successful.")
    auth_service.set_auth_cookie(response, result["token"])
    return response


async def login(payload: LoginRequest) -> JSONResponse:
    """Handle user login and issue HTTP-only JWT cookie."""
    result = await auth_service.login_user(payload)
    response = ApiResponse.success(result["user"], "Login successful.")
    auth_service.set_auth_cookie(response, result["token"])
    return response


async def logout() -> JSONResponse:
    """Clear authentication cookie and log user out."""
    response = ApiResponse.success(None, "Logged out successfully.")
    auth_service.clear_auth_cookie(response)
    return response
