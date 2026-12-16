"""MongoDB repository for Folder collection CRUD operations."""

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from pymongo import ASCENDING, DESCENDING

from app.config.database import get_database, is_db_connected
from app.models.folder_model import FOLDERS_COLLECTION, build_folder_document
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.folder_repository")


class FolderRepository:
    """Data access layer for the `folders` MongoDB collection."""

    @staticmethod
    def _collection():
        return get_database()[FOLDERS_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on `folders`."""
        if not is_db_connected():
            return
        try:
            await self._collection().create_index([("user", ASCENDING)], background=True)
            await self._collection().create_index(
                [("user", ASCENDING), ("name", ASCENDING)],
                background=True,
            )
        except Exception as exc:
            logger.warning("[FolderRepository] Index creation skipped: %s", exc)

    async def create_folder(
        self,
        *,
        user_id: str,
        name: str,
        color: str = "#10b981",
        icon: str = "folder",
        parent_folder: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert a new folder document."""
        user_oid = to_object_id(user_id, "user identifier")
        parent_oid = to_object_id(parent_folder, "parent folder") if parent_folder else None
        doc = build_folder_document(
            name=name,
            user_id=user_oid,
            color=color,
            icon=icon,
            parent_folder=parent_oid,
        )
        result = await self._collection().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """Return all folders owned by user sorted newest first."""
        user_oid = to_object_id(user_id, "user identifier")
        cursor = self._collection().find({"user": user_oid}).sort("createdAt", DESCENDING)
        return await cursor.to_list(length=500)

    async def find_by_id_and_user(self, folder_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """Find a single folder owned by the user."""
        folder_oid = to_object_id(folder_id, "folder identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._collection().find_one({"_id": folder_oid, "user": user_oid})

    async def update_folder(
        self,
        folder_id: str,
        user_id: str,
        updates: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        """Update folder fields and return updated document."""
        folder_oid = to_object_id(folder_id, "folder identifier")
        user_oid = to_object_id(user_id, "user identifier")
        payload = {**updates, "updatedAt": datetime.now(timezone.utc)}
        return await self._collection().find_one_and_update(
            {"_id": folder_oid, "user": user_oid},
            {"$set": payload},
            return_document=True,
        )

    async def delete_folder(self, folder_id: str, user_id: str) -> bool:
        """Delete a folder owned by user."""
        folder_oid = to_object_id(folder_id, "folder identifier")
        user_oid = to_object_id(user_id, "user identifier")
        result = await self._collection().delete_one({"_id": folder_oid, "user": user_oid})
        return result.deleted_count > 0

    async def count_by_user(self, user_id: str) -> int:
        """Count total folders owned by user."""
        user_oid = to_object_id(user_id, "user identifier")
        return await self._collection().count_documents({"user": user_oid})


folder_repository = FolderRepository()
