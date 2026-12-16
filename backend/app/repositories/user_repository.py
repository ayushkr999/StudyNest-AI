"""MongoDB repository for User collection CRUD operations."""

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from pymongo import ASCENDING

from app.config.database import get_database, is_db_connected
from app.models.user_model import USERS_COLLECTION, build_user_document
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.user_repository")


class UserRepository:
    """Data access layer for the `users` MongoDB collection."""

    @staticmethod
    def _collection():
        return get_database()[USERS_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive unique email index on `users`."""
        if not is_db_connected():
            return
        try:
            await self._collection().create_index(
                [("email", ASCENDING)],
                unique=True,
                background=True,
            )
        except Exception as exc:
            logger.warning("[UserRepository] Index creation skipped: %s", exc)

    async def find_by_email(self, email: str, include_password: bool = False) -> Optional[dict[str, Any]]:
        """Find a user by normalized lowercase email."""
        projection = None if include_password else {"password": 0}
        return await self._collection().find_one(
            {"email": email.strip().lower()},
            projection=projection,
        )

    async def find_by_id(self, user_id: str, include_password: bool = False) -> Optional[dict[str, Any]]:
        """Find a user by ObjectId or string id."""
        oid = to_object_id(user_id, "user identifier")
        projection = None if include_password else {"password": 0}
        return await self._collection().find_one({"_id": oid}, projection=projection)

    async def create_user(self, *, name: str, email: str, hashed_password: str) -> dict[str, Any]:
        """Insert a new user document and return the created record without password."""
        doc = build_user_document(
            name=name,
            email=email,
            hashed_password=hashed_password,
        )
        result = await self._collection().insert_one(doc)
        doc["_id"] = result.inserted_id
        doc.pop("password", None)
        return doc

    async def update_profile(self, user_id: str, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Update profile fields on an existing user and return updated document."""
        oid = to_object_id(user_id, "user identifier")
        payload = {**updates, "updatedAt": datetime.now(timezone.utc)}
        return await self._collection().find_one_and_update(
            {"_id": oid},
            {"$set": payload},
            return_document=True,
            projection={"password": 0},
        )

    async def update_password(self, user_id: str, hashed_password: str) -> bool:
        """Replace user's hashed password and update timestamp."""
        oid = to_object_id(user_id, "user identifier")
        result = await self._collection().update_one(
            {"_id": oid},
            {
                "$set": {
                    "password": hashed_password,
                    "updatedAt": datetime.now(timezone.utc),
                }
            },
        )
        return result.matched_count > 0


user_repository = UserRepository()
