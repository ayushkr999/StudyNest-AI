"""Quiz and QuizAttempt entity models and MongoDB collection metadata."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

QUIZZES_COLLECTION = "quizzes"
QUIZ_ATTEMPTS_COLLECTION = "quizattempts"


def build_quiz_document(
    *,
    title: str,
    description: str,
    topic: str,
    difficulty: str,
    questions: list[dict[str, Any]],
    user_id: ObjectId,
    note_id: Optional[ObjectId] = None,
    document_id: Optional[ObjectId] = None,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose Quiz schema."""
    now = datetime.now(timezone.utc)
    valid_diff = difficulty if difficulty in ("easy", "medium", "hard") else "medium"
    return {
        "title": title.strip(),
        "description": description or "",
        "topic": topic.strip(),
        "difficulty": valid_diff,
        "questions": questions,
        "user": user_id,
        "note": note_id,
        "document": document_id,
        "createdAt": now,
        "updatedAt": now,
    }


def build_quiz_attempt_document(
    *,
    quiz_id: ObjectId,
    user_id: ObjectId,
    answers: list[dict[str, Any]],
    score: int,
    total_questions: int,
    percentage: int,
    weak_topics: list[str],
    time_spent_seconds: int = 0,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose QuizAttempt schema."""
    now = datetime.now(timezone.utc)
    return {
        "quiz": quiz_id,
        "user": user_id,
        "answers": answers,
        "score": score,
        "totalQuestions": total_questions,
        "percentage": percentage,
        "weakTopics": weak_topics,
        "timeSpentSeconds": max(0, int(time_spent_seconds)),
        "createdAt": now,
        "updatedAt": now,
    }
