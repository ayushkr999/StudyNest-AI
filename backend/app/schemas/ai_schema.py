"""Pydantic schemas for AI Study Assistant endpoints."""

from typing import Optional
from pydantic import BaseModel, Field


class SummarizeRequest(BaseModel):
    """Request schema for summarizing a note or folder."""

    style: str = "detailed"


class ExplainConceptRequest(BaseModel):
    """Request schema for Feynman concept explanation."""

    concept: str = Field(..., min_length=1)
    context: str = ""
    targetAudience: str = "university student"


class ExamQuestionsRequest(BaseModel):
    """Request schema for generating exam-oriented questions."""

    noteId: Optional[str] = None
    topic: Optional[str] = None
    count: int = Field(default=5, ge=1, le=20)


class RevisionNotesRequest(BaseModel):
    """Request schema for generating last-minute revision sheets."""

    noteId: Optional[str] = None
    topic: Optional[str] = None


class StudyChatMessage(BaseModel):
    """Single message item in conversational study session history."""

    role: str = "user"
    content: str = ""


class StudyChatRequest(BaseModel):
    """Request schema for interactive AI study chat."""

    messages: list[StudyChatMessage] = Field(default_factory=list)
    userQuery: str = ""
