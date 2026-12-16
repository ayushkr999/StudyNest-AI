"""MongoDB repository for FlashcardDeck and Flashcard collections."""

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from pymongo import ASCENDING, DESCENDING

from app.config.database import get_database, is_db_connected
from app.models.document_model import DOCUMENTS_COLLECTION
from app.models.flashcard_model import (
    FLASHCARDS_COLLECTION,
    FLASHCARD_DECKS_COLLECTION,
    build_flashcard_deck_document,
    build_flashcard_document,
)
from app.models.note_model import NOTES_COLLECTION
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.flashcard_repository")


class FlashcardRepository:
    """Data access layer for `flashcarddecks` and `flashcards` collections."""

    @staticmethod
    def _decks_col():
        return get_database()[FLASHCARD_DECKS_COLLECTION]

    @staticmethod
    def _cards_col():
        return get_database()[FLASHCARDS_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on flashcard collections."""
        if not is_db_connected():
            return
        try:
            await self._decks_col().create_index(
                [("user", ASCENDING), ("updatedAt", DESCENDING)], background=True
            )
            await self._cards_col().create_index(
                [("deck", ASCENDING), ("nextReviewDate", ASCENDING)], background=True
            )
            await self._cards_col().create_index(
                [("user", ASCENDING), ("status", ASCENDING)], background=True
            )
        except Exception as exc:
            logger.warning("[FlashcardRepository] Index creation skipped: %s", exc)

    async def create_deck(
        self,
        *,
        user_id: str,
        title: str,
        description: str = "",
        folder_id: Optional[str] = None,
        document_id: Optional[str] = None,
        note_id: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Insert a new flashcard deck."""
        doc = build_flashcard_deck_document(
            title=title,
            user_id=to_object_id(user_id, "user identifier"),
            description=description,
            folder_id=to_object_id(folder_id, "folder identifier") if folder_id else None,
            document_id=to_object_id(document_id, "document identifier") if document_id else None,
            note_id=to_object_id(note_id, "note identifier") if note_id else None,
            tags=tags,
        )
        result = await self._decks_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_decks_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List user decks with populated `note` and `document` titles."""
        user_oid = to_object_id(user_id, "user identifier")
        pipeline = [
            {"$match": {"user": user_oid}},
            {"$sort": {"updatedAt": -1}},
            *self._deck_populate_stages(),
        ]
        cursor = await self._decks_col().aggregate(pipeline)
        return await cursor.to_list(length=500)

    async def find_deck_by_id_and_user(
        self,
        deck_id: str,
        user_id: str,
        populate_refs: bool = False,
    ) -> Optional[dict[str, Any]]:
        """Fetch a single deck owned by user."""
        deck_oid = to_object_id(deck_id, "deck identifier")
        user_oid = to_object_id(user_id, "user identifier")
        if not populate_refs:
            return await self._decks_col().find_one({"_id": deck_oid, "user": user_oid})

        pipeline = [
            {"$match": {"_id": deck_oid, "user": user_oid}},
            *self._deck_populate_stages(),
        ]
        rows = await (await self._decks_col().aggregate(pipeline)).to_list(length=1)
        return rows[0] if rows else None

    async def delete_deck_and_cards(self, deck_id: str, user_id: str) -> bool:
        """Delete a deck and all cards inside it if owned by user."""
        deck_oid = to_object_id(deck_id, "deck identifier")
        user_oid = to_object_id(user_id, "user identifier")
        deleted = await self._decks_col().find_one_and_delete(
            {"_id": deck_oid, "user": user_oid}
        )
        if not deleted:
            return False
        await self._cards_col().delete_many({"deck": deck_oid})
        return True

    async def increment_deck_card_count(self, deck_id: str, delta: int) -> None:
        """Atomically adjust `cardCount` and touch `updatedAt` on a deck."""
        deck_oid = to_object_id(deck_id, "deck identifier")
        await self._decks_col().update_one(
            {"_id": deck_oid},
            {
                "$inc": {"cardCount": delta},
                "$set": {"updatedAt": datetime.now(timezone.utc)},
            },
        )

    async def create_card(
        self,
        *,
        deck_id: str,
        user_id: str,
        front: str,
        back: str,
        hint: str = "",
        difficulty: str = "medium",
    ) -> dict[str, Any]:
        """Insert a single flashcard into a deck."""
        doc = build_flashcard_document(
            deck_id=to_object_id(deck_id, "deck identifier"),
            user_id=to_object_id(user_id, "user identifier"),
            front=front,
            back=back,
            hint=hint,
            difficulty=difficulty,
        )
        result = await self._cards_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def create_cards_bulk(
        self,
        *,
        deck_id: str,
        user_id: str,
        cards_data: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Insert multiple flashcards into a deck in one operation."""
        deck_oid = to_object_id(deck_id, "deck identifier")
        user_oid = to_object_id(user_id, "user identifier")
        docs = [
            build_flashcard_document(
                deck_id=deck_oid,
                user_id=user_oid,
                front=c["front"],
                back=c["back"],
                hint=c.get("hint", ""),
                difficulty=c.get("difficulty", "medium"),
            )
            for c in cards_data
        ]
        if not docs:
            return []
        result = await self._cards_col().insert_many(docs)
        for doc, inserted_id in zip(docs, result.inserted_ids):
            doc["_id"] = inserted_id
        return docs

    async def find_cards_by_deck(self, deck_id: str, user_id: str) -> list[dict[str, Any]]:
        """List all cards inside a deck sorted oldest first."""
        deck_oid = to_object_id(deck_id, "deck identifier")
        user_oid = to_object_id(user_id, "user identifier")
        cursor = self._cards_col().find({"deck": deck_oid, "user": user_oid}).sort(
            "createdAt", ASCENDING
        )
        return await cursor.to_list(length=1000)

    async def find_card_by_id_and_user(
        self, card_id: str, user_id: str
    ) -> Optional[dict[str, Any]]:
        """Fetch a single flashcard owned by user."""
        card_oid = to_object_id(card_id, "card identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._cards_col().find_one({"_id": card_oid, "user": user_oid})

    async def update_card(
        self, card_id: str, user_id: str, updates: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        """Update flashcard fields and return updated document."""
        card_oid = to_object_id(card_id, "card identifier")
        user_oid = to_object_id(user_id, "user identifier")
        payload = {**updates, "updatedAt": datetime.now(timezone.utc)}
        return await self._cards_col().find_one_and_update(
            {"_id": card_oid, "user": user_oid},
            {"$set": payload},
            return_document=True,
        )

    async def delete_card(self, card_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """Delete a flashcard owned by user and return the deleted document."""
        card_oid = to_object_id(card_id, "card identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._cards_col().find_one_and_delete(
            {"_id": card_oid, "user": user_oid}
        )

    @staticmethod
    def _deck_populate_stages() -> list[dict[str, Any]]:
        return [
            {
                "$lookup": {
                    "from": NOTES_COLLECTION,
                    "localField": "note",
                    "foreignField": "_id",
                    "as": "_noteRef",
                    "pipeline": [{"$project": {"_id": 1, "title": 1}}],
                }
            },
            {
                "$lookup": {
                    "from": DOCUMENTS_COLLECTION,
                    "localField": "document",
                    "foreignField": "_id",
                    "as": "_docRef",
                    "pipeline": [{"$project": {"_id": 1, "title": 1}}],
                }
            },
            {
                "$addFields": {
                    "note": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_noteRef"}, 0]},
                            "then": {"$arrayElemAt": ["$_noteRef", 0]},
                            "else": None,
                        }
                    },
                    "document": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_docRef"}, 0]},
                            "then": {"$arrayElemAt": ["$_docRef", 0]},
                            "else": None,
                        }
                    },
                }
            },
            {"$project": {"_noteRef": 0, "_docRef": 0}},
        ]


flashcard_repository = FlashcardRepository()
