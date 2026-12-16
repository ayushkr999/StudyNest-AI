"""MongoDB repository for Note collection CRUD and aggregation queries."""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Optional
from pymongo import ASCENDING, DESCENDING, TEXT

from app.config.database import get_database, is_db_connected
from app.models.folder_model import FOLDERS_COLLECTION
from app.models.note_model import NOTES_COLLECTION, build_note_document
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.note_repository")

ALLOWED_SORT_FIELDS = {"updatedAt", "createdAt", "lastEditedAt", "title"}

_FOLDER_LOOKUP_STAGES = [
    {
        "$lookup": {
            "from": FOLDERS_COLLECTION,
            "localField": "folder",
            "foreignField": "_id",
            "as": "_folderDoc",
            "pipeline": [{"$project": {"_id": 1, "name": 1, "color": 1, "icon": 1}}],
        }
    },
    {
        "$addFields": {
            "folder": {
                "$cond": {
                    "if": {"$gt": [{"$size": "$_folderDoc"}, 0]},
                    "then": {"$arrayElemAt": ["$_folderDoc", 0]},
                    "else": None,
                }
            }
        }
    },
    {"$project": {"_folderDoc": 0}},
]


class NoteRepository:
    """Data access layer for the `notes` MongoDB collection."""

    @staticmethod
    def _collection():
        return get_database()[NOTES_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on `notes`."""
        if not is_db_connected():
            return
        try:
            col = self._collection()
            await col.create_index([("user", ASCENDING)], background=True)
            await col.create_index([("folder", ASCENDING)], background=True)
            await col.create_index([("user", ASCENDING), ("updatedAt", DESCENDING)], background=True)
            await col.create_index([("user", ASCENDING), ("isPinned", DESCENDING)], background=True)
            await col.create_index([("title", TEXT), ("content", TEXT)], background=True)
        except Exception as exc:
            logger.warning("[NoteRepository] Index creation skipped: %s", exc)

    async def create_note(
        self,
        *,
        user_id: str,
        title: str,
        content: str,
        folder_id: Optional[str] = None,
        tags: Optional[list[str]] = None,
        is_pinned: bool = False,
    ) -> dict[str, Any]:
        """Insert a new note document."""
        user_oid = to_object_id(user_id, "user identifier")
        folder_oid = to_object_id(folder_id, "folder identifier") if folder_id else None
        doc = build_note_document(
            title=title,
            content=content,
            user_id=user_oid,
            folder_id=folder_oid,
            tags=tags,
            is_pinned=is_pinned,
        )
        result = await self._collection().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_by_id_and_user(
        self,
        note_id: str,
        user_id: str,
        populate_folder: bool = True,
    ) -> Optional[dict[str, Any]]:
        """Fetch a single note owned by user, optionally populating folder."""
        note_oid = to_object_id(note_id, "note identifier")
        user_oid = to_object_id(user_id, "user identifier")
        if not populate_folder:
            return await self._collection().find_one({"_id": note_oid, "user": user_oid})

        pipeline = [
            {"$match": {"_id": note_oid, "user": user_oid}},
            *_FOLDER_LOOKUP_STAGES,
        ]
        results = await (await self._collection().aggregate(pipeline)).to_list(length=1)
        return results[0] if results else None

    async def find_by_folder_and_user(self, folder_id: str, user_id: str) -> list[dict[str, Any]]:
        """Fetch all notes inside a specific folder owned by user."""
        folder_oid = to_object_id(folder_id, "folder identifier")
        user_oid = to_object_id(user_id, "user identifier")
        cursor = self._collection().find({"folder": folder_oid, "user": user_oid})
        return await cursor.to_list(length=500)

    async def find_notes(
        self,
        *,
        user_id: str,
        folder: Optional[str] = None,
        search: Optional[str] = None,
        tag: Optional[str] = None,
        is_pinned: Optional[bool] = None,
        is_archived: bool = False,
        sort_by: str = "updatedAt",
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        """Query paginated notes with search, folder, tag, pin, and archive filters."""
        user_oid = to_object_id(user_id, "user identifier")
        match_filter: dict[str, Any] = {
            "user": user_oid,
            "isArchived": is_archived if is_archived else {"$ne": True},
        }

        if folder is not None:
            if folder in ("null", "", "root"):
                match_filter["folder"] = None
            else:
                match_filter["folder"] = to_object_id(folder, "folder identifier")

        if tag:
            match_filter["tags"] = tag

        if is_pinned is not None:
            match_filter["isPinned"] = is_pinned

        if search:
            pattern = re.escape(search.strip())
            regex = {"$regex": pattern, "$options": "i"}
            match_filter["$or"] = [
                {"title": regex},
                {"content": regex},
                {"tags": regex},
            ]

        sort_field = sort_by if sort_by in ALLOWED_SORT_FIELDS else "updatedAt"
        direction = 1 if sort_order == "asc" else -1
        sort_spec: dict[str, int] = {}
        if is_pinned is None:
            sort_spec["isPinned"] = -1
        sort_spec[sort_field] = direction

        safe_page = max(1, page)
        safe_limit = max(1, min(limit, 200))
        skip = (safe_page - 1) * safe_limit

        pipeline = [
            {"$match": match_filter},
            {"$sort": sort_spec},
            {"$skip": skip},
            {"$limit": safe_limit},
            *_FOLDER_LOOKUP_STAGES,
        ]
        notes = await (await self._collection().aggregate(pipeline)).to_list(length=safe_limit)
        total = await self._collection().count_documents(match_filter)
        return notes, total

    async def find_recent(self, user_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """Return recently edited non-archived notes with populated folder."""
        user_oid = to_object_id(user_id, "user identifier")
        safe_limit = max(1, min(limit, 50))
        pipeline = [
            {"$match": {"user": user_oid, "isArchived": {"$ne": True}}},
            {"$sort": {"lastEditedAt": -1, "updatedAt": -1}},
            {"$limit": safe_limit},
            *_FOLDER_LOOKUP_STAGES,
        ]
        return await (await self._collection().aggregate(pipeline)).to_list(length=safe_limit)

    async def update_note(
        self,
        note_id: str,
        user_id: str,
        updates: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        """Update note fields and return updated note with populated folder."""
        note_oid = to_object_id(note_id, "note identifier")
        user_oid = to_object_id(user_id, "user identifier")
        now = datetime.now(timezone.utc)
        payload = {**updates, "lastEditedAt": now, "updatedAt": now}
        updated = await self._collection().find_one_and_update(
            {"_id": note_oid, "user": user_oid},
            {"$set": payload},
            return_document=True,
        )
        if not updated:
            return None
        return await self.find_by_id_and_user(note_id, user_id, populate_folder=True)

    async def toggle_pin(self, note_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """Toggle `isPinned` boolean on a note owned by user."""
        note_oid = to_object_id(note_id, "note identifier")
        user_oid = to_object_id(user_id, "user identifier")
        existing = await self._collection().find_one({"_id": note_oid, "user": user_oid})
        if not existing:
            return None
        new_pinned = not bool(existing.get("isPinned", False))
        return await self._collection().find_one_and_update(
            {"_id": note_oid, "user": user_oid},
            {"$set": {"isPinned": new_pinned, "updatedAt": datetime.now(timezone.utc)}},
            return_document=True,
        )

    async def delete_note(self, note_id: str, user_id: str) -> bool:
        """Delete a note owned by user."""
        note_oid = to_object_id(note_id, "note identifier")
        user_oid = to_object_id(user_id, "user identifier")
        result = await self._collection().delete_one({"_id": note_oid, "user": user_oid})
        return result.deleted_count > 0

    async def detach_folder(self, folder_id: str, user_id: str) -> int:
        """Set `folder = None` on all notes in a deleted folder."""
        folder_oid = to_object_id(folder_id, "folder identifier")
        user_oid = to_object_id(user_id, "user identifier")
        result = await self._collection().update_many(
            {"folder": folder_oid, "user": user_oid},
            {"$set": {"folder": None, "updatedAt": datetime.now(timezone.utc)}},
        )
        return result.modified_count

    async def count_by_folder(self, user_id: str) -> dict[str, int]:
        """Aggregate note counts per folder for a given user."""
        user_oid = to_object_id(user_id, "user identifier")
        pipeline = [
            {
                "$match": {
                    "user": user_oid,
                    "folder": {"$ne": None},
                    "isArchived": {"$ne": True},
                }
            },
            {"$group": {"_id": "$folder", "count": {"$sum": 1}}},
        ]
        rows = await (await self._collection().aggregate(pipeline)).to_list(length=500)
        return {str(row["_id"]): row["count"] for row in rows}

    async def count_by_user(self, user_id: str) -> int:
        """Count active (non-archived) notes owned by user."""
        user_oid = to_object_id(user_id, "user identifier")
        return await self._collection().count_documents(
            {"user": user_oid, "isArchived": {"$ne": True}}
        )


note_repository = NoteRepository()
