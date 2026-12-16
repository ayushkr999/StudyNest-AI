"""AI Quiz Generator API routes (`/api/quizzes`)."""

from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Request

from app.controllers import quiz_controller
from app.dependencies.auth import get_current_user
from app.middleware.rate_limiter import limiter
from app.schemas.quiz_schema import GenerateQuizRequest, SubmitQuizAttemptRequest

router = APIRouter(tags=["Quizzes"])


@router.post("/generate")
@limiter.limit("30/minute")
async def generate_quiz(
    request: Request,
    payload: GenerateQuizRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await quiz_controller.generate_quiz(current_user, payload)


@router.get("")
@router.get("/", include_in_schema=False)
async def get_quizzes(current_user: dict[str, Any] = Depends(get_current_user)):
    return await quiz_controller.get_quizzes(current_user)


@router.get("/attempts")
async def get_attempts(
    current_user: dict[str, Any] = Depends(get_current_user),
    quizId: Optional[str] = Query(default=None),
):
    return await quiz_controller.get_attempts(current_user, quiz_id=quizId)


@router.get("/{quiz_id}")
async def get_quiz_by_id(
    quiz_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await quiz_controller.get_quiz_by_id(current_user, quiz_id)


@router.post("/{quiz_id}/attempt")
async def submit_attempt(
    quiz_id: str,
    payload: SubmitQuizAttemptRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await quiz_controller.submit_attempt(current_user, quiz_id, payload)
