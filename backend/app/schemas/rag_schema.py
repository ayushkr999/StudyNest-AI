"""Pydantic schemas for RAG endpoints."""

from typing import Optional
from pydantic import BaseModel, Field


class AskQuestionRequest(BaseModel):
    """Request schema for POST /api/rag/chat/ask."""

    question: str = Field(..., min_length=1)
    sessionId: Optional[str] = None
    documentId: Optional[str] = None
    documentIds: list[str] = Field(default_factory=list)
