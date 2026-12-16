"""Standardized JSON response helper preserving Express ApiResponse shape."""

from typing import Any
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


class ApiResponse:
    """Factory for StudyNest AI standard JSON responses."""

    @staticmethod
    def success(
        data: Any = None,
        message: str = "Success",
        status_code: int = 200,
    ) -> JSONResponse:
        """Return a standardized success response envelope."""
        payload = {
            "statusCode": status_code,
            "success": status_code < 400,
            "message": message,
            "data": jsonable_encoder(data),
        }
        return JSONResponse(status_code=status_code, content=payload)

    @staticmethod
    def created(
        data: Any = None,
        message: str = "Created successfully",
    ) -> JSONResponse:
        """Return a standardized HTTP 201 Created response envelope."""
        return ApiResponse.success(data=data, message=message, status_code=201)

    @staticmethod
    def error(
        message: str = "An error occurred",
        status_code: int = 500,
        errors: Any = None,
    ) -> JSONResponse:
        """Return a standardized error response envelope."""
        payload = {
            "statusCode": status_code,
            "success": False,
            "message": message,
            "errors": jsonable_encoder(errors),
        }
        return JSONResponse(status_code=status_code, content=payload)
