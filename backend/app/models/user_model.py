"""User entity model and MongoDB collection metadata."""

from datetime import datetime, timezone
from typing import Any

USERS_COLLECTION = "users"

DEFAULT_STUDY_GOALS = "Ace upcoming exams and retain key concepts."


def build_user_document(
    *,
    name: str,
    email: str,
    hashed_password: str,
    bio: str = "",
    study_goals: str = DEFAULT_STUDY_GOALS,
    avatar: str = "",
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose User schema."""
    now = datetime.now(timezone.utc)
    return {
        "name": name.strip(),
        "email": email.strip().lower(),
        "password": hashed_password,
        "avatar": avatar,
        "bio": bio,
        "studyGoals": study_goals,
        "createdAt": now,
        "updatedAt": now,
    }
