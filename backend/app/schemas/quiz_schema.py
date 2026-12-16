"""Pydantic schemas for AI Quiz generation and attempt submission."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class GenerateQuizRequest(BaseModel):
    """Request schema for POST /api/quizzes/generate."""

    topic: Optional[str] = None
    noteId: Optional[str] = None
    documentId: Optional[str] = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    questionCount: int = Field(default=5, ge=1, le=20)


class QuizAnswerInput(BaseModel):
    """Single user answer entry for quiz submission."""

    questionIndex: int = Field(..., ge=0)
    selectedOption: str = ""


class SubmitQuizAttemptRequest(BaseModel):
    """Request schema for POST /api/quizzes/:id/attempt."""

    answers: list[QuizAnswerInput] = Field(default_factory=list)
    timeSpentSeconds: int = Field(default=0, ge=0)


class GeneratedQuizQuestion(BaseModel):
    """Structured LLM output schema for a single MCQ."""

    question: str = Field(..., min_length=1)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correctAnswer: str = Field(..., min_length=1)
    explanation: str = ""


class GeneratedQuizOutput(BaseModel):
    """Structured LLM output schema for an AI-generated quiz."""

    title: str = Field(..., min_length=1)
    description: str = ""
    questions: list[GeneratedQuizQuestion] = Field(..., min_length=1)
