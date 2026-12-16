"""MongoDB repository for StudyRoom and RoomMessage collections."""

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from pymongo import ASCENDING, DESCENDING

from app.config.database import get_database, is_db_connected
from app.models.study_room_model import (
    ROOM_MESSAGES_COLLECTION,
    STUDY_ROOMS_COLLECTION,
    build_room_message_document,
    build_study_room_document,
)
from app.models.user_model import USERS_COLLECTION
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.study_room_repository")

_USER_PUBLIC_PROJECTION = {"_id": 1, "name": 1, "email": 1, "avatar": 1}


class StudyRoomRepository:
    """Data access layer for `studyrooms` and `roommessages` collections."""

    @staticmethod
    def _rooms_col():
        return get_database()[STUDY_ROOMS_COLLECTION]

    @staticmethod
    def _messages_col():
        return get_database()[ROOM_MESSAGES_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on study room collections."""
        if not is_db_connected():
            return
        try:
            await self._rooms_col().create_index([("code", ASCENDING)], unique=True, background=True)
            await self._rooms_col().create_index([("owner", ASCENDING)], background=True)
            await self._messages_col().create_index(
                [("room", ASCENDING), ("createdAt", ASCENDING)], background=True
            )
        except Exception as exc:
            logger.warning("[StudyRoomRepository] Index creation skipped: %s", exc)

    async def find_by_code_raw(self, code: str) -> Optional[dict[str, Any]]:
        """Fetch raw StudyRoom document by uppercase join code."""
        return await self._rooms_col().find_one({"code": code.strip().upper()})

    async def find_by_id_raw(self, room_id: str) -> Optional[dict[str, Any]]:
        """Fetch raw StudyRoom document by ID."""
        room_oid = to_object_id(room_id, "room identifier")
        return await self._rooms_col().find_one({"_id": room_oid})

    async def create_room(
        self,
        *,
        name: str,
        description: str,
        code: str,
        owner_id: str,
        is_private: bool = False,
    ) -> dict[str, Any]:
        """Insert a new StudyRoom and return populated document."""
        owner_oid = to_object_id(owner_id, "user identifier")
        doc = build_study_room_document(
            name=name,
            description=description,
            code=code,
            owner_id=owner_oid,
            is_private=is_private,
        )
        result = await self._rooms_col().insert_one(doc)
        populated = await self.find_active_by_code_populated(code)
        if populated:
            return populated
        doc["_id"] = result.inserted_id
        return doc

    async def find_active_by_code_populated(
        self, code: str, populate_members: bool = False
    ) -> Optional[dict[str, Any]]:
        """Fetch an active room by code with populated `owner` (and optionally `members.user`)."""
        pipeline: list[dict[str, Any]] = [
            {"$match": {"code": code.strip().upper(), "active": True}},
            *self._owner_lookup_stages(),
        ]
        if populate_members:
            pipeline.extend(self._members_lookup_stages())

        rows = await (await self._rooms_col().aggregate(pipeline)).to_list(length=1)
        return rows[0] if rows else None

    async def add_member(self, room_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """Append a user to `members` of an active room."""
        room_oid = to_object_id(room_id, "room identifier")
        user_oid = to_object_id(user_id, "user identifier")
        now = datetime.now(timezone.utc)
        return await self._rooms_col().find_one_and_update(
            {"_id": room_oid, "members.user": {"$ne": user_oid}},
            {
                "$push": {
                    "members": {
                        "user": user_oid,
                        "role": "member",
                        "joinedAt": now,
                    }
                },
                "$set": {"updatedAt": now},
            },
            return_document=True,
        )

    async def find_rooms_by_member(self, user_id: str) -> list[dict[str, Any]]:
        """List active study rooms where user is a member, with populated owner."""
        user_oid = to_object_id(user_id, "user identifier")
        pipeline = [
            {"$match": {"members.user": user_oid, "active": True}},
            {"$sort": {"updatedAt": -1}},
            *self._owner_lookup_stages(),
        ]
        cursor = await self._rooms_col().aggregate(pipeline)
        return await cursor.to_list(length=200)

    async def create_message(
        self,
        *,
        room_id: str,
        user_id: Optional[str],
        sender_name: str,
        content: str,
        is_ai: bool = False,
    ) -> dict[str, Any]:
        """Insert a RoomMessage into MongoDB."""
        room_oid = to_object_id(room_id, "room identifier")
        user_oid = to_object_id(user_id, "user identifier") if user_id else None
        doc = build_room_message_document(
            room_id=room_oid,
            user_id=user_oid,
            sender_name=sender_name,
            content=content,
            is_ai=is_ai,
        )
        result = await self._messages_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_messages_by_room(self, room_id: str, limit: int = 100) -> list[dict[str, Any]]:
        """Fetch recent room messages sorted chronologically with populated user info."""
        room_oid = to_object_id(room_id, "room identifier")
        pipeline = [
            {"$match": {"room": room_oid}},
            {"$sort": {"createdAt": ASCENDING}},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": USERS_COLLECTION,
                    "localField": "user",
                    "foreignField": "_id",
                    "as": "_userRef",
                    "pipeline": [{"$project": {"_id": 1, "name": 1, "avatar": 1}}],
                }
            },
            {
                "$addFields": {
                    "user": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_userRef"}, 0]},
                            "then": {"$arrayElemAt": ["$_userRef", 0]},
                            "else": None,
                        }
                    }
                }
            },
            {"$project": {"_userRef": 0}},
        ]
        cursor = await self._messages_col().aggregate(pipeline)
        return await cursor.to_list(length=limit)

    @staticmethod
    def _owner_lookup_stages() -> list[dict[str, Any]]:
        return [
            {
                "$lookup": {
                    "from": USERS_COLLECTION,
                    "localField": "owner",
                    "foreignField": "_id",
                    "as": "_ownerRef",
                    "pipeline": [{"$project": _USER_PUBLIC_PROJECTION}],
                }
            },
            {
                "$addFields": {
                    "owner": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_ownerRef"}, 0]},
                            "then": {"$arrayElemAt": ["$_ownerRef", 0]},
                            "else": None,
                        }
                    }
                }
            },
            {"$project": {"_ownerRef": 0}},
        ]

    @staticmethod
    def _members_lookup_stages() -> list[dict[str, Any]]:
        return [
            {
                "$lookup": {
                    "from": USERS_COLLECTION,
                    "localField": "members.user",
                    "foreignField": "_id",
                    "as": "_memberUsers",
                    "pipeline": [{"$project": _USER_PUBLIC_PROJECTION}],
                }
            },
            {
                "$addFields": {
                    "members": {
                        "$map": {
                            "input": "$members",
                            "as": "m",
                            "in": {
                                "_id": "$$m._id",
                                "role": "$$m.role",
                                "joinedAt": "$$m.joinedAt",
                                "user": {
                                    "$arrayElemAt": [
                                        {
                                            "$filter": {
                                                "input": "$_memberUsers",
                                                "as": "u",
                                                "cond": {"$eq": ["$$u._id", "$$m.user"]},
                                            }
                                        },
                                        0,
                                    ]
                                },
                            },
                        }
                    }
                }
            },
            {"$project": {"_memberUsers": 0}},
        ]


study_room_repository = StudyRoomRepository()
