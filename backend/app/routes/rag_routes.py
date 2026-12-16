"""PDF Library & RAG API routes (`/api/rag`)."""

from typing import Any, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile

from app.controllers import rag_controller
from app.dependencies.auth import get_current_user
from app.middleware.rate_limiter import limiter
from app.schemas.rag_schema import AskQuestionRequest

router = APIRouter(tags=["RAG"])


@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.upload_document(current_user, file, title, background_tasks)


@router.post("/documents/{document_id}/retry")
async def retry_indexing(
    document_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.retry_indexing(current_user, document_id)


@router.get("/documents")
async def get_documents(current_user: dict[str, Any] = Depends(get_current_user)):
    return await rag_controller.get_documents(current_user)


@router.get("/documents/{document_id}")
async def get_document_by_id(
    document_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.get_document_by_id(current_user, document_id)


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.delete_document(current_user, document_id)


@router.post("/chat/ask")
@limiter.limit("30/minute")
async def ask_question(
    request: Request,
    payload: AskQuestionRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.ask_question(current_user, payload)


@router.get("/chat/sessions")
async def get_chat_sessions(current_user: dict[str, Any] = Depends(get_current_user)):
    return await rag_controller.get_chat_sessions(current_user)


@router.get("/chat/sessions/{session_id}")
async def get_session_messages(
    session_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.get_session_messages(current_user, session_id)


@router.delete("/chat/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await rag_controller.delete_chat_session(current_user, session_id)
