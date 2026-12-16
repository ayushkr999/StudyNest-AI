"""Authentication business logic (JWT, bcrypt, cookies, register, login)."""

from datetime import datetime, timedelta, timezone
from typing import Any
import bcrypt
import jwt
from fastapi.responses import Response

from app.config.settings import settings
from app.models.user_model import DEFAULT_STUDY_GOALS
from app.repositories.user_repository import user_repository
from app.schemas.auth_schema import LoginRequest, RegisterRequest
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt (10 rounds, compatible with bcryptjs)."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt ($2a$/$2b$) hash."""
    if not hashed_password:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def generate_token(user_id: str) -> str:
    """Generate an HS256 JWT matching Node's `{ id: userId }` payload."""
    now = datetime.now(timezone.utc)
    payload = {
        "id": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=settings.jwt_expire_seconds),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate an HS256 JWT token."""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError as exc:
        raise ApiError(401, "Invalid or expired session. Please log in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise ApiError(401, "Invalid or expired session. Please log in again.") from exc


def format_user_dto(user: dict[str, Any]) -> dict[str, Any]:
    """Serialize a MongoDB user document into the public User DTO."""
    created_at = user.get("createdAt")
    return {
        "id": str(user["_id"]),
        "name": user.get("name", ""),
        "email": user.get("email", ""),
        "bio": user.get("bio", ""),
        "studyGoals": user.get("studyGoals", DEFAULT_STUDY_GOALS),
        "avatar": user.get("avatar", ""),
        "createdAt": serialize_doc(created_at),
    }


def set_auth_cookie(response: Response, token: str) -> None:
    """Attach HTTP-only JWT authentication cookie to response."""
    response.set_cookie(
        key="token",
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
        max_age=settings.jwt_expire_seconds,
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    """Clear the HTTP-only JWT authentication cookie."""
    response.delete_cookie(
        key="token",
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
        path="/",
    )


async def register_user(payload: RegisterRequest) -> dict[str, Any]:
    """Register a new user account and return public user DTO + JWT."""
    existing = await user_repository.find_by_email(payload.email)
    if existing:
        raise ApiError(409, "An account with this email already exists.")

    hashed = hash_password(payload.password)
    user = await user_repository.create_user(
        name=payload.name,
        email=payload.email,
        hashed_password=hashed,
    )
    token = generate_token(str(user["_id"]))
    return {"user": format_user_dto(user), "token": token}


async def login_user(payload: LoginRequest) -> dict[str, Any]:
    """Authenticate credentials and return public user DTO + JWT."""
    user = await user_repository.find_by_email(payload.email, include_password=True)
    if not user:
        raise ApiError(401, "Invalid email or password.")

    if not verify_password(payload.password, user.get("password", "")):
        raise ApiError(401, "Invalid email or password.")

    token = generate_token(str(user["_id"]))
    return {"user": format_user_dto(user), "token": token}
