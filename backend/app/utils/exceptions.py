"""Custom application exception definitions."""

from typing import Any


class ApiError(Exception):
    """Structured HTTP API exception matching StudyNest error response format."""

    def __init__(
        self,
        status_code: int,
        message: str,
        errors: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.errors = errors
        self.success = False
