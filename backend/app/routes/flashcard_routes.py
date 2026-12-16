"""Flashcards API routes (`/api/flashcards`)."""

from typing import Any
from fastapi import APIRouter, Depends, Request

from app.controllers import flashcard_controller
from app.dependencies.auth import get_current_user
from app.middleware.rate_limiter import limiter
from app.schemas.flashcard_schema import (
    AddCardRequest,
    CreateDeckRequest,
    GenerateFlashcardsRequest,
    ReviewCardRequest,
    UpdateCardRequest,
)

router = APIRouter(tags=["Flashcards"])


@router.post("/decks")
async def create_deck(
    payload: CreateDeckRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.create_deck(current_user, payload)


@router.get("/decks")
async def get_decks(current_user: dict[str, Any] = Depends(get_current_user)):
    return await flashcard_controller.get_decks(current_user)


@router.get("/decks/{deck_id}")
async def get_deck_by_id(
    deck_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.get_deck_by_id(current_user, deck_id)


@router.delete("/decks/{deck_id}")
async def delete_deck(
    deck_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.delete_deck(current_user, deck_id)


@router.post("/decks/{deck_id}/cards")
async def add_card(
    deck_id: str,
    payload: AddCardRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.add_card(current_user, deck_id, payload)


@router.put("/cards/{card_id}")
async def update_card(
    card_id: str,
    payload: UpdateCardRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.update_card(current_user, card_id, payload)


@router.delete("/cards/{card_id}")
async def delete_card(
    card_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.delete_card(current_user, card_id)


@router.patch("/cards/{card_id}/review")
async def review_card(
    card_id: str,
    payload: ReviewCardRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.review_card(current_user, card_id, payload)


@router.post("/generate")
@limiter.limit("30/minute")
async def generate_cards(
    request: Request,
    payload: GenerateFlashcardsRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await flashcard_controller.generate_cards(current_user, payload)
