"""AI Study Assistant API routes (`/api/ai`)."""

from typing import Any
from fastapi import APIRouter, Body, Depends, Request

from app.controllers import ai_controller
from app.dependencies.auth import get_current_user
from app.middleware.rate_limiter import limiter
from app.schemas.ai_schema import (
    ExamQuestionsRequest,
    ExplainConceptRequest,
    RevisionNotesRequest,
    StudyChatRequest,
    SummarizeRequest,
)

router = APIRouter(tags=["AI Study Assistant"])


@router.post("/summarize-note/{note_id}")
@limiter.limit("30/minute")
async def summarize_note(
    request: Request,
    note_id: str,
    payload: SummarizeRequest = Body(default_factory=SummarizeRequest),
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await ai_controller.summarize_note(current_user, note_id, payload)


@router.post("/summarize-folder/{folder_id}")
@limiter.limit("30/minute")
async def summarize_folder(
    request: Request,
    folder_id: str,
    payload: SummarizeRequest = Body(default_factory=SummarizeRequest),
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await ai_controller.summarize_folder(current_user, folder_id, payload)


@router.post("/explain-concept")
@limiter.limit("30/minute")
async def explain_concept(
    request: Request,
    payload: ExplainConceptRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await ai_controller.explain_concept(payload)


@router.post("/exam-questions")
@limiter.limit("30/minute")
async def generate_exam_questions(
    request: Request,
    payload: ExamQuestionsRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await ai_controller.generate_exam_questions(current_user, payload)


@router.post("/revision-notes")
@limiter.limit("30/minute")
async def generate_revision_notes(
    request: Request,
    payload: RevisionNotesRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await ai_controller.generate_revision_notes(current_user, payload)


@router.post("/chat")
@limiter.limit("30/minute")
async def chat_with_ai(
    request: Request,
    payload: StudyChatRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await ai_controller.chat_with_ai(payload)
