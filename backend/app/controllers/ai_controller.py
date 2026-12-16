"""Controller for AI Study Assistant endpoints."""

from typing import Any
from fastapi.responses import JSONResponse

from app.schemas.ai_schema import (
    ExamQuestionsRequest,
    ExplainConceptRequest,
    RevisionNotesRequest,
    StudyChatRequest,
    SummarizeRequest,
)
from app.services import ai_service
from app.utils.api_response import ApiResponse


async def summarize_note(
    current_user: dict[str, Any],
    note_id: str,
    payload: SummarizeRequest,
) -> JSONResponse:
    """Summarize a single note."""
    summary = await ai_service.summarize_note(current_user["id"], note_id, payload)
    return ApiResponse.success({"summary": summary}, "Summary generated successfully.")


async def summarize_folder(
    current_user: dict[str, Any],
    folder_id: str,
    payload: SummarizeRequest,
) -> JSONResponse:
    """Summarize all notes inside a folder."""
    summary = await ai_service.summarize_folder(current_user["id"], folder_id, payload)
    return ApiResponse.success({"summary": summary}, "Folder summary generated successfully.")


async def explain_concept(payload: ExplainConceptRequest) -> JSONResponse:
    """Explain a concept using the Feynman technique."""
    explanation = await ai_service.explain_concept(payload)
    return ApiResponse.success({"explanation": explanation}, "Concept explained successfully.")


async def generate_exam_questions(
    current_user: dict[str, Any],
    payload: ExamQuestionsRequest,
) -> JSONResponse:
    """Generate exam-style questions and grading criteria."""
    questions = await ai_service.generate_exam_questions(current_user["id"], payload)
    return ApiResponse.success({"questions": questions}, "Exam questions generated.")


async def generate_revision_notes(
    current_user: dict[str, Any],
    payload: RevisionNotesRequest,
) -> JSONResponse:
    """Generate last-minute active-recall revision notes."""
    revision_notes = await ai_service.generate_revision_notes(current_user["id"], payload)
    return ApiResponse.success({"revisionNotes": revision_notes}, "Revision notes generated.")


async def chat_with_ai(payload: StudyChatRequest) -> JSONResponse:
    """Handle interactive conversational study session."""
    response = await ai_service.general_study_chat(payload)
    return ApiResponse.success({"response": response}, "Response generated.")
