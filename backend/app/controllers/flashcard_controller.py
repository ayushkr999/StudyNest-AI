"""Controller for Flashcard Deck and Card endpoints."""

from typing import Any
from fastapi.responses import JSONResponse

from app.schemas.flashcard_schema import (
    AddCardRequest,
    CreateDeckRequest,
    GenerateFlashcardsRequest,
    ReviewCardRequest,
    UpdateCardRequest,
)
from app.services import flashcard_service
from app.utils.api_response import ApiResponse


async def create_deck(
    current_user: dict[str, Any], payload: CreateDeckRequest
) -> JSONResponse:
    """Create a manual flashcard deck."""
    deck = await flashcard_service.create_deck(current_user["id"], payload)
    return ApiResponse.created(deck, "Flashcard deck created.")


async def get_decks(current_user: dict[str, Any]) -> JSONResponse:
    """List user's flashcard decks."""
    decks = await flashcard_service.get_decks(current_user["id"])
    return ApiResponse.success(decks, "Decks retrieved.")


async def get_deck_by_id(current_user: dict[str, Any], deck_id: str) -> JSONResponse:
    """Retrieve deck details and all its flashcards."""
    result = await flashcard_service.get_deck_by_id(current_user["id"], deck_id)
    return ApiResponse.success(result, "Deck and cards retrieved.")


async def delete_deck(current_user: dict[str, Any], deck_id: str) -> JSONResponse:
    """Delete a flashcard deck and its cards."""
    await flashcard_service.delete_deck(current_user["id"], deck_id)
    return ApiResponse.success(None, "Deck deleted.")


async def add_card(
    current_user: dict[str, Any], deck_id: str, payload: AddCardRequest
) -> JSONResponse:
    """Add a card to a deck."""
    card = await flashcard_service.add_card(current_user["id"], deck_id, payload)
    return ApiResponse.created(card, "Card added to deck.")


async def update_card(
    current_user: dict[str, Any], card_id: str, payload: UpdateCardRequest
) -> JSONResponse:
    """Update a flashcard."""
    card = await flashcard_service.update_card(current_user["id"], card_id, payload)
    return ApiResponse.success(card, "Card updated.")


async def delete_card(current_user: dict[str, Any], card_id: str) -> JSONResponse:
    """Delete a flashcard."""
    await flashcard_service.delete_card(current_user["id"], card_id)
    return ApiResponse.success(None, "Card deleted.")


async def review_card(
    current_user: dict[str, Any], card_id: str, payload: ReviewCardRequest
) -> JSONResponse:
    """Record a spaced-repetition review for a card."""
    card = await flashcard_service.review_card(current_user["id"], card_id, payload)
    return ApiResponse.success(card, "Review recorded.")


async def generate_cards(
    current_user: dict[str, Any], payload: GenerateFlashcardsRequest
) -> JSONResponse:
    """Generate flashcards using Groq AI."""
    result = await flashcard_service.generate_cards_with_ai(current_user["id"], payload)
    return ApiResponse.created(result, "Flashcards generated with AI.")
