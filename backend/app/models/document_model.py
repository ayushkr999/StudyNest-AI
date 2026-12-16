"""Document, ChatSession, and ChatMessage entity models for RAG."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

DOCUMENTS_COLLECTION = "documents"
CHAT_SESSIONS_COLLECTION = "chatsessions"
CHAT_MESSAGES_COLLECTION = "chatmessages"


def build_document_record(
    *,
    title: str,
    original_name: str,
    file_path: str,
    file_size: int,
    user_id: ObjectId,
    collection_name: str,
    mime_type: str = "application/pdf",
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose Document schema."""
    now = datetime.now(timezone.utc)
    return {
        "title": title.strip(),
        "originalName": original_name,
        "filePath": file_path,
        "fileSize": file_size,
        "mimeType": mime_type or "application/pdf",
        "totalPages": 0,
        "chunkCount": 0,
        "status": "pending",
        "errorMessage": None,
        "user": user_id,
        "collectionName": collection_name,
        "metadata": {},
        "createdAt": now,
        "updatedAt": now,
    }


def build_chat_session_record(
    *,
    title: str,
    user_id: ObjectId,
    document_id: Optional[ObjectId],
    is_multi_doc: bool,
    selected_documents: list[ObjectId],
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose ChatSession schema."""
    now = datetime.now(timezone.utc)
    return {
        "title": title.strip() or "New Study Conversation",
        "user": user_id,
        "document": document_id,
        "isMultiDoc": is_multi_doc,
        "selectedDocuments": selected_documents,
        "lastMessageAt": now,
        "createdAt": now,
        "updatedAt": now,
    }


def build_chat_message_record(
    *,
    session_id: ObjectId,
    user_id: ObjectId,
    role: str,
    content: str,
    sources: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose ChatMessage schema."""
    now = datetime.now(timezone.utc)
    return {
        "session": session_id,
        "user": user_id,
        "role": role,
        "content": content,
        "sources": sources or [],
        "createdAt": now,
        "updatedAt": now,
    }
