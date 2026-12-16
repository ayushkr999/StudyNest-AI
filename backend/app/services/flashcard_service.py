"""Business logic service for Flashcards, spaced repetition, and Groq generation."""

from datetime import datetime, timedelta, timezone
from typing import Any

from app.ai.llm import invoke_structured_chain
from app.ai.prompts.quiz_prompts import GENERATE_FLASHCARDS_PROMPT
from app.repositories.document_repository import document_repository
from app.repositories.flashcard_repository import flashcard_repository
from app.repositories.note_repository import note_repository
from app.schemas.flashcard_schema import (
    AddCardRequest,
    CreateDeckRequest,
    GenerateFlashcardsRequest,
    GeneratedFlashcardsOutput,
    ReviewCardRequest,
    UpdateCardRequest,
)
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc


async def create_deck(user_id: str, payload: CreateDeckRequest) -> dict[str, Any]:
    """Create a manual flashcard deck."""
    deck = await flashcard_repository.create_deck(
        user_id=user_id,
        title=payload.title,
        description=payload.description or "",
        folder_id=payload.folder,
        document_id=payload.document,
        note_id=payload.note,
        tags=payload.tags or [],
    )
    return serialize_doc(deck)


async def get_decks(user_id: str) -> list[dict[str, Any]]:
    """List all flashcard decks owned by user."""
    decks = await flashcard_repository.find_decks_by_user(user_id)
    return serialize_doc(decks)


async def get_deck_by_id(user_id: str, deck_id: str) -> dict[str, Any]:
    """Return deck details and all cards in the deck."""
    deck = await flashcard_repository.find_deck_by_id_and_user(
        deck_id, user_id, populate_refs=True
    )
    if not deck:
        raise ApiError(404, "Flashcard deck not found.")

    cards = await flashcard_repository.find_cards_by_deck(deck_id, user_id)
    return {
        "deck": serialize_doc(deck),
        "cards": serialize_doc(cards),
    }


async def delete_deck(user_id: str, deck_id: str) -> bool:
    """Delete a flashcard deck and all its cards."""
    deleted = await flashcard_repository.delete_deck_and_cards(deck_id, user_id)
    if not deleted:
        raise ApiError(404, "Flashcard deck not found.")
    return True


async def add_card(user_id: str, deck_id: str, payload: AddCardRequest) -> dict[str, Any]:
    """Add a flashcard manually to a user-owned deck."""
    deck = await flashcard_repository.find_deck_by_id_and_user(deck_id, user_id)
    if not deck:
        raise ApiError(404, "Flashcard deck not found.")

    card = await flashcard_repository.create_card(
        deck_id=deck_id,
        user_id=user_id,
        front=payload.front,
        back=payload.back,
        hint=payload.hint or "",
        difficulty=payload.difficulty,
    )
    await flashcard_repository.increment_deck_card_count(deck_id, 1)
    return serialize_doc(card)


async def update_card(user_id: str, card_id: str, payload: UpdateCardRequest) -> dict[str, Any]:
    """Edit an existing flashcard owned by user."""
    updates: dict[str, Any] = {}
    if payload.front is not None:
        updates["front"] = payload.front.strip()
    if payload.back is not None:
        updates["back"] = payload.back.strip()
    if payload.hint is not None:
        updates["hint"] = payload.hint.strip()
    if payload.difficulty is not None:
        updates["difficulty"] = payload.difficulty

    if not updates:
        existing = await flashcard_repository.find_card_by_id_and_user(card_id, user_id)
        if not existing:
            raise ApiError(404, "Flashcard not found.")
        return serialize_doc(existing)

    updated = await flashcard_repository.update_card(card_id, user_id, updates)
    if not updated:
        raise ApiError(404, "Flashcard not found.")
    return serialize_doc(updated)


async def delete_card(user_id: str, card_id: str) -> bool:
    """Delete a flashcard owned by user and decrement its deck's card count."""
    deleted = await flashcard_repository.delete_card(card_id, user_id)
    if not deleted:
        raise ApiError(404, "Flashcard not found.")
    await flashcard_repository.increment_deck_card_count(str(deleted["deck"]), -1)
    return True


async def review_card(user_id: str, card_id: str, payload: ReviewCardRequest) -> dict[str, Any]:
    """Update spaced-repetition scheduling based on user recall rating."""
    card = await flashcard_repository.find_card_by_id_and_user(card_id, user_id)
    if not card:
        raise ApiError(404, "Flashcard not found.")

    now = datetime.now(timezone.utc)
    review_count = int(card.get("reviewCount", 0)) + 1
    interval_days = int(card.get("intervalDays", 1))
    ease_factor = float(card.get("easeFactor", 2.5))

    if payload.status == "known":
        interval_days = max(1, round(interval_days * ease_factor))
        ease_factor = min(3.0, ease_factor + 0.1)
    else:
        interval_days = 1
        ease_factor = max(1.3, ease_factor - 0.2)

    next_review = now + timedelta(days=interval_days)
    updated = await flashcard_repository.update_card(
        card_id,
        user_id,
        {
            "reviewCount": review_count,
            "lastReviewedAt": now,
            "status": payload.status,
            "intervalDays": interval_days,
            "easeFactor": round(ease_factor, 2),
            "nextReviewDate": next_review,
        },
    )
    return serialize_doc(updated)


async def generate_cards_with_ai(
    user_id: str, payload: GenerateFlashcardsRequest
) -> dict[str, Any]:
    """Generate flashcards using Groq structured output and store them in MongoDB."""
    source_text = ""
    deck_title = (payload.topic or "").strip() or "AI Generated Deck"

    if payload.noteId:
        note = await note_repository.find_by_id_and_user(
            payload.noteId, user_id, populate_folder=False
        )
        if note:
            source_text = f"Title: {note.get('title', '')}\nContent:\n{note.get('content', '')}"
            deck_title = f"Flashcards: {note.get('title', 'Note')}"
    elif payload.documentId:
        doc = await document_repository.find_document_by_id_and_user(
            payload.documentId, user_id
        )
        if doc:
            source_text = f"Document: {doc.get('title', '')}"
            deck_title = f"Flashcards: {doc.get('title', 'Document')}"
    elif payload.topic and payload.topic.strip():
        source_text = f"Topic: {payload.topic.strip()}"

    if not source_text:
        raise ApiError(400, "Please provide a note, document, or topic to generate flashcards.")

    generated = await invoke_structured_chain(
        GENERATE_FLASHCARDS_PROMPT,
        {
            "count": payload.count,
            "source_text": source_text[:20000],
        },
        GeneratedFlashcardsOutput,
        temperature=0.3,
    )

    target_deck = None
    if payload.deckId:
        target_deck = await flashcard_repository.find_deck_by_id_and_user(
            payload.deckId, user_id
        )

    if target_deck is None:
        target_deck = await flashcard_repository.create_deck(
            user_id=user_id,
            title=deck_title,
            description=f"AI-generated flashcards for {deck_title}",
            note_id=payload.noteId,
            document_id=payload.documentId,
        )

    deck_id = str(target_deck["_id"])
    cards_payload = [
        {
            "front": card.front,
            "back": card.back,
            "hint": card.hint,
            "difficulty": card.difficulty,
        }
        for card in generated.cards[: payload.count]
    ]
    inserted = await flashcard_repository.create_cards_bulk(
        deck_id=deck_id,
        user_id=user_id,
        cards_data=cards_payload,
    )
    await flashcard_repository.increment_deck_card_count(deck_id, len(inserted))
    refreshed_deck = await flashcard_repository.find_deck_by_id_and_user(deck_id, user_id)

    return {
        "deck": serialize_doc(refreshed_deck or target_deck),
        "cards": serialize_doc(inserted),
    }
