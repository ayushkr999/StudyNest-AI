"""Pydantic schemas for Flashcard decks, cards, and AI generation."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class CreateDeckRequest(BaseModel):
    """Request schema for POST /api/flashcards/decks."""

    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = ""
    folder: Optional[str] = None
    document: Optional[str] = None
    note: Optional[str] = None
    tags: Optional[list[str]] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Deck title is required.")
        return cleaned


class AddCardRequest(BaseModel):
    """Request schema for POST /api/flashcards/decks/:deckId/cards."""

    front: str = Field(..., min_length=1)
    back: str = Field(..., min_length=1)
    hint: Optional[str] = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    @field_validator("front", "back")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Front and back content cannot be empty.")
        return cleaned


class UpdateCardRequest(BaseModel):
    """Request schema for PUT /api/flashcards/cards/:cardId."""

    front: Optional[str] = Field(default=None, min_length=1)
    back: Optional[str] = Field(default=None, min_length=1)
    hint: Optional[str] = None
    difficulty: Optional[Literal["easy", "medium", "hard"]] = None


class ReviewCardRequest(BaseModel):
    """Request schema for PATCH /api/flashcards/cards/:cardId/review."""

    status: Literal["learning", "known", "needs_revision"]


class GenerateFlashcardsRequest(BaseModel):
    """Request schema for POST /api/flashcards/generate."""

    deckId: Optional[str] = None
    noteId: Optional[str] = None
    documentId: Optional[str] = None
    topic: Optional[str] = None
    count: int = Field(default=5, ge=1, le=20)


class GeneratedFlashcardItem(BaseModel):
    """Structured LLM output schema for a single generated flashcard."""

    front: str = Field(..., min_length=1)
    back: str = Field(..., min_length=1)
    hint: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"


class GeneratedFlashcardsOutput(BaseModel):
    """Structured LLM output wrapper for flashcard batch generation."""

    cards: list[GeneratedFlashcardItem] = Field(..., min_length=1)
