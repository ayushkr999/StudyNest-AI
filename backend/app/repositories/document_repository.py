"""MongoDB repository for RAG Documents, ChatSessions, and ChatMessages."""

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

from app.config.database import get_database, is_db_connected
from app.models.document_model import (
    CHAT_MESSAGES_COLLECTION,
    CHAT_SESSIONS_COLLECTION,
    DOCUMENTS_COLLECTION,
    build_chat_message_record,
    build_chat_session_record,
    build_document_record,
)
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.document_repository")


class DocumentRepository:
    """Data access layer for `documents`, `chatsessions`, and `chatmessages`."""

    @staticmethod
    def _docs_col():
        return get_database()[DOCUMENTS_COLLECTION]

    @staticmethod
    def _sessions_col():
        return get_database()[CHAT_SESSIONS_COLLECTION]

    @staticmethod
    def _messages_col():
        return get_database()[CHAT_MESSAGES_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on RAG collections."""
        if not is_db_connected():
            return
        try:
            await self._docs_col().create_index([("user", ASCENDING)], background=True)
            await self._docs_col().create_index([("status", ASCENDING)], background=True)
            await self._docs_col().create_index(
                [("user", ASCENDING), ("createdAt", DESCENDING)], background=True
            )
            await self._sessions_col().create_index([("user", ASCENDING)], background=True)
            await self._sessions_col().create_index(
                [("user", ASCENDING), ("updatedAt", DESCENDING)], background=True
            )
            await self._messages_col().create_index(
                [("session", ASCENDING), ("createdAt", ASCENDING)], background=True
            )
        except Exception as exc:
            logger.warning("[DocumentRepository] Index creation skipped: %s", exc)

    async def create_document(
        self,
        *,
        title: str,
        original_name: str,
        file_path: str,
        file_size: int,
        user_id: str,
        collection_name: str,
        mime_type: str = "application/pdf",
    ) -> dict[str, Any]:
        """Insert a new uploaded PDF document record."""
        user_oid = to_object_id(user_id, "user identifier")
        doc = build_document_record(
            title=title,
            original_name=original_name,
            file_path=file_path,
            file_size=file_size,
            user_id=user_oid,
            collection_name=collection_name,
            mime_type=mime_type,
        )
        result = await self._docs_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_documents_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List all documents belonging to user sorted newest first."""
        user_oid = to_object_id(user_id, "user identifier")
        cursor = self._docs_col().find({"user": user_oid}).sort("createdAt", DESCENDING)
        return await cursor.to_list(length=500)

    async def find_document_by_id_and_user(
        self, document_id: str, user_id: str
    ) -> Optional[dict[str, Any]]:
        """Fetch a single document owned by user."""
        doc_oid = to_object_id(document_id, "document identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._docs_col().find_one({"_id": doc_oid, "user": user_oid})

    async def find_documents_by_ids_and_user(
        self, document_ids: list[str], user_id: str
    ) -> list[dict[str, Any]]:
        """Fetch multiple documents owned by user."""
        user_oid = to_object_id(user_id, "user identifier")
        doc_oids = [to_object_id(did, "document identifier") for did in document_ids]
        cursor = self._docs_col().find({"_id": {"$in": doc_oids}, "user": user_oid})
        return await cursor.to_list(length=len(doc_oids) or 1)

    async def update_document_status(
        self,
        document_id: str,
        user_id: str,
        *,
        status: str,
        total_pages: Optional[int] = None,
        chunk_count: Optional[int] = None,
        error_message: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        """Update document indexing status and metadata."""
        doc_oid = to_object_id(document_id, "document identifier")
        user_oid = to_object_id(user_id, "user identifier")
        updates: dict[str, Any] = {
            "status": status,
            "errorMessage": error_message,
            "updatedAt": datetime.now(timezone.utc),
        }
        if total_pages is not None:
            updates["totalPages"] = total_pages
        if chunk_count is not None:
            updates["chunkCount"] = chunk_count
        if collection_name is not None:
            updates["collectionName"] = collection_name

        return await self._docs_col().find_one_and_update(
            {"_id": doc_oid, "user": user_oid},
            {"$set": updates},
            return_document=True,
        )

    async def delete_document(self, document_id: str, user_id: str) -> bool:
        """Delete a document record owned by user."""
        doc_oid = to_object_id(document_id, "document identifier")
        user_oid = to_object_id(user_id, "user identifier")
        result = await self._docs_col().delete_one({"_id": doc_oid, "user": user_oid})
        return result.deleted_count > 0

    async def create_chat_session(
        self,
        *,
        title: str,
        user_id: str,
        document_ids: list[str],
    ) -> dict[str, Any]:
        """Create a new RAG chat session."""
        user_oid = to_object_id(user_id, "user identifier")
        doc_oids = [to_object_id(did, "document identifier") for did in document_ids]
        single_doc = doc_oids[0] if len(doc_oids) == 1 else None
        doc = build_chat_session_record(
            title=title,
            user_id=user_oid,
            document_id=single_doc,
            is_multi_doc=len(doc_oids) > 1,
            selected_documents=doc_oids,
        )
        result = await self._sessions_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_session_by_id_and_user(
        self, session_id: str, user_id: str
    ) -> Optional[dict[str, Any]]:
        """Find a chat session owned by user."""
        sess_oid = to_object_id(session_id, "session identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._sessions_col().find_one({"_id": sess_oid, "user": user_oid})

    async def find_sessions_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List user chat sessions sorted by `lastMessageAt` desc with populated `document`."""
        user_oid = to_object_id(user_id, "user identifier")
        pipeline = [
            {"$match": {"user": user_oid}},
            {"$sort": {"lastMessageAt": -1}},
            {
                "$lookup": {
                    "from": DOCUMENTS_COLLECTION,
                    "localField": "document",
                    "foreignField": "_id",
                    "as": "_docRef",
                    "pipeline": [{"$project": {"_id": 1, "title": 1, "originalName": 1}}],
                }
            },
            {
                "$addFields": {
                    "document": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_docRef"}, 0]},
                            "then": {"$arrayElemAt": ["$_docRef", 0]},
                            "else": None,
                        }
                    }
                }
            },
            {"$project": {"_docRef": 0}},
        ]
        cursor = await self._sessions_col().aggregate(pipeline)
        return await cursor.to_list(length=200)

    async def touch_session(self, session_id: str) -> None:
        """Update `lastMessageAt` and `updatedAt` on a chat session."""
        sess_oid = to_object_id(session_id, "session identifier")
        now = datetime.now(timezone.utc)
        await self._sessions_col().update_one(
            {"_id": sess_oid},
            {"$set": {"lastMessageAt": now, "updatedAt": now}},
        )

    async def delete_session_and_messages(self, session_id: str, user_id: str) -> bool:
        """Delete a chat session and all its messages if owned by user."""
        sess_oid = to_object_id(session_id, "session identifier")
        user_oid = to_object_id(user_id, "user identifier")
        deleted = await self._sessions_col().find_one_and_delete(
            {"_id": sess_oid, "user": user_oid}
        )
        if not deleted:
            return False
        await self._messages_col().delete_many({"session": sess_oid})
        return True

    async def create_chat_message(
        self,
        *,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        sources: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Insert a user or assistant RAG chat message."""
        sess_oid = to_object_id(session_id, "session identifier")
        user_oid = to_object_id(user_id, "user identifier")
        formatted_sources: list[dict[str, Any]] = []
        for src in sources or []:
            doc_id = src.get("documentId")
            formatted_sources.append(
                {
                    "documentId": ObjectId(doc_id) if doc_id else None,
                    "documentName": src.get("documentName"),
                    "pageNumber": src.get("pageNumber"),
                    "score": src.get("score"),
                    "textSnippet": src.get("textSnippet"),
                }
            )
        doc = build_chat_message_record(
            session_id=sess_oid,
            user_id=user_oid,
            role=role,
            content=content,
            sources=formatted_sources,
        )
        result = await self._messages_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_messages_by_session(self, session_id: str) -> list[dict[str, Any]]:
        """Fetch all messages in a chat session sorted chronologically."""
        sess_oid = to_object_id(session_id, "session identifier")
        cursor = self._messages_col().find({"session": sess_oid}).sort("createdAt", ASCENDING)
        return await cursor.to_list(length=500)


document_repository = DocumentRepository()
