"""Controller for AI Quiz Generator and Attempt evaluation endpoints."""

from typing import Any, Optional
from fastapi.responses import JSONResponse

from app.schemas.quiz_schema import GenerateQuizRequest, SubmitQuizAttemptRequest
from app.services import quiz_service
from app.utils.api_response import ApiResponse


async def generate_quiz(
    current_user: dict[str, Any], payload: GenerateQuizRequest
) -> JSONResponse:
    """Generate an AI quiz."""
    quiz = await quiz_service.generate_quiz(current_user["id"], payload)
    return ApiResponse.created(quiz, "Quiz generated successfully.")


async def get_quizzes(current_user: dict[str, Any]) -> JSONResponse:
    """List user's quizzes."""
    quizzes = await quiz_service.get_quizzes(current_user["id"])
    return ApiResponse.success(quizzes, "Quizzes retrieved.")


async def get_quiz_by_id(current_user: dict[str, Any], quiz_id: str) -> JSONResponse:
    """Retrieve a single quiz without exposing correct answers."""
    quiz = await quiz_service.get_quiz_by_id(current_user["id"], quiz_id)
    return ApiResponse.success(quiz, "Quiz retrieved.")


async def submit_attempt(
    current_user: dict[str, Any], quiz_id: str, payload: SubmitQuizAttemptRequest
) -> JSONResponse:
    """Submit and evaluate a quiz attempt."""
    attempt = await quiz_service.submit_quiz_attempt(current_user["id"], quiz_id, payload)
    return ApiResponse.created(attempt, "Quiz submitted and evaluated.")


async def get_attempts(
    current_user: dict[str, Any], quiz_id: Optional[str] = None
) -> JSONResponse:
    """Retrieve quiz attempt history."""
    attempts = await quiz_service.get_quiz_attempts(current_user["id"], quiz_id=quiz_id)
    return ApiResponse.success(attempts, "Quiz attempts retrieved.")
