"""Controller for PDF Library and RAG Question Answering endpoints."""

from typing import Any, Optional
from fastapi import BackgroundTasks, UploadFile
from fastapi.responses import JSONResponse

from app.schemas.rag_schema import AskQuestionRequest
from app.services import rag_service
from app.utils.api_response import ApiResponse


async def upload_document(
    current_user: dict[str, Any],
    file: UploadFile,
    title: Optional[str],
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    """Handle PDF upload and schedule background vector indexing."""
    doc, doc_id = await rag_service.upload_and_schedule_indexing(
        user_id=current_user["id"],
        file=file,
        title=title,
    )
    background_tasks.add_task(rag_service.run_background_indexing, doc_id, current_user["id"])
    return ApiResponse.created(
        doc,
        "PDF uploaded successfully. Vector indexing is underway.",
    )


async def retry_indexing(current_user: dict[str, Any], document_id: str) -> JSONResponse:
    """Re-run PDF extraction and Pinecone indexing synchronously."""
    doc = await rag_service.process_and_index_pdf(document_id, current_user["id"])
    return ApiResponse.success(doc, "Document indexed successfully.")


async def get_documents(current_user: dict[str, Any]) -> JSONResponse:
    """List user's uploaded PDF documents."""
    docs = await rag_service.get_documents(current_user["id"])
    return ApiResponse.success(docs, "Documents retrieved.")


async def get_document_by_id(current_user: dict[str, Any], document_id: str) -> JSONResponse:
    """Retrieve single PDF document metadata."""
    doc = await rag_service.get_document_by_id(document_id, current_user["id"])
    return ApiResponse.success(doc, "Document details retrieved.")


async def delete_document(current_user: dict[str, Any], document_id: str) -> JSONResponse:
    """Delete PDF document and purge vectors from Pinecone."""
    await rag_service.delete_document(document_id, current_user["id"])
    return ApiResponse.success(None, "Document and associated vectors deleted successfully.")


async def ask_question(
    current_user: dict[str, Any],
    payload: AskQuestionRequest,
) -> JSONResponse:
    """Answer question using Sentence Transformers embeddings, Pinecone filtering, and Groq LLM."""
    result = await rag_service.ask_document_question(current_user["id"], payload)
    return ApiResponse.success(result, "Response retrieved successfully.")


async def get_chat_sessions(current_user: dict[str, Any]) -> JSONResponse:
    """List RAG chat sessions."""
    sessions = await rag_service.get_chat_sessions(current_user["id"])
    return ApiResponse.success(sessions, "Chat sessions retrieved.")


async def get_session_messages(current_user: dict[str, Any], session_id: str) -> JSONResponse:
    """Retrieve full message history for a RAG chat session."""
    data = await rag_service.get_session_messages(session_id, current_user["id"])
    return ApiResponse.success(data, "Chat history retrieved.")


async def delete_chat_session(current_user: dict[str, Any], session_id: str) -> JSONResponse:
    """Delete a RAG chat session."""
    await rag_service.delete_chat_session(session_id, current_user["id"])
    return ApiResponse.success(None, "Chat session deleted.")
