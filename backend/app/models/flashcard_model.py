"""FlashcardDeck and Flashcard entity models and MongoDB collection metadata."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

FLASHCARD_DECKS_COLLECTION = "flashcarddecks"
FLASHCARDS_COLLECTION = "flashcards"


def build_flashcard_deck_document(
    *,
    title: str,
    user_id: ObjectId,
    description: str = "",
    folder_id: Optional[ObjectId] = None,
    document_id: Optional[ObjectId] = None,
    note_id: Optional[ObjectId] = None,
    tags: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose FlashcardDeck schema."""
    now = datetime.now(timezone.utc)
    cleaned_tags = [str(t).strip() for t in (tags or []) if str(t).strip()]
    return {
        "title": title.strip(),
        "description": description or "",
        "user": user_id,
        "folder": folder_id,
        "document": document_id,
        "note": note_id,
        "cardCount": 0,
        "tags": cleaned_tags,
        "createdAt": now,
        "updatedAt": now,
    }


def build_flashcard_document(
    *,
    deck_id: ObjectId,
    user_id: ObjectId,
    front: str,
    back: str,
    hint: str = "",
    difficulty: str = "medium",
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose Flashcard schema."""
    now = datetime.now(timezone.utc)
    valid_diff = difficulty if difficulty in ("easy", "medium", "hard") else "medium"
    return {
        "deck": deck_id,
        "user": user_id,
        "front": front.strip(),
        "back": back.strip(),
        "hint": (hint or "").strip(),
        "difficulty": valid_diff,
        "status": "learning",
        "reviewCount": 0,
        "intervalDays": 1,
        "easeFactor": 2.5,
        "nextReviewDate": now,
        "lastReviewedAt": None,
        "createdAt": now,
        "updatedAt": now,
    }
