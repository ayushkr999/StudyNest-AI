"""MongoDB repository for Quiz and QuizAttempt collections."""

import logging
from typing import Any, Optional
from pymongo import ASCENDING, DESCENDING

from app.config.database import get_database, is_db_connected
from app.models.quiz_model import (
    QUIZ_ATTEMPTS_COLLECTION,
    QUIZZES_COLLECTION,
    build_quiz_attempt_document,
    build_quiz_document,
)
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.quiz_repository")


class QuizRepository:
    """Data access layer for `quizzes` and `quizattempts` collections."""

    @staticmethod
    def _quizzes_col():
        return get_database()[QUIZZES_COLLECTION]

    @staticmethod
    def _attempts_col():
        return get_database()[QUIZ_ATTEMPTS_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on quiz collections."""
        if not is_db_connected():
            return
        try:
            await self._quizzes_col().create_index(
                [("user", ASCENDING), ("createdAt", DESCENDING)], background=True
            )
            await self._attempts_col().create_index(
                [("user", ASCENDING), ("createdAt", DESCENDING)], background=True
            )
            await self._attempts_col().create_index([("quiz", ASCENDING)], background=True)
        except Exception as exc:
            logger.warning("[QuizRepository] Index creation skipped: %s", exc)

    async def create_quiz(
        self,
        *,
        user_id: str,
        title: str,
        description: str,
        topic: str,
        difficulty: str,
        questions: list[dict[str, Any]],
        note_id: Optional[str] = None,
        document_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert a generated quiz document."""
        doc = build_quiz_document(
            title=title,
            description=description,
            topic=topic,
            difficulty=difficulty,
            questions=questions,
            user_id=to_object_id(user_id, "user identifier"),
            note_id=to_object_id(note_id, "note identifier") if note_id else None,
            document_id=to_object_id(document_id, "document identifier") if document_id else None,
        )
        result = await self._quizzes_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_quizzes_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List all quizzes owned by user sorted newest first."""
        user_oid = to_object_id(user_id, "user identifier")
        cursor = self._quizzes_col().find({"user": user_oid}).sort("createdAt", DESCENDING)
        return await cursor.to_list(length=500)

    async def find_quiz_by_id_and_user(
        self, quiz_id: str, user_id: str
    ) -> Optional[dict[str, Any]]:
        """Fetch a single quiz owned by user."""
        quiz_oid = to_object_id(quiz_id, "quiz identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._quizzes_col().find_one({"_id": quiz_oid, "user": user_oid})

    async def create_attempt(
        self,
        *,
        quiz_id: str,
        user_id: str,
        answers: list[dict[str, Any]],
        score: int,
        total_questions: int,
        percentage: int,
        weak_topics: list[str],
        time_spent_seconds: int = 0,
    ) -> dict[str, Any]:
        """Insert an evaluated quiz attempt."""
        doc = build_quiz_attempt_document(
            quiz_id=to_object_id(quiz_id, "quiz identifier"),
            user_id=to_object_id(user_id, "user identifier"),
            answers=answers,
            score=score,
            total_questions=total_questions,
            percentage=percentage,
            weak_topics=weak_topics,
            time_spent_seconds=time_spent_seconds,
        )
        result = await self._attempts_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_attempts_by_user(
        self, user_id: str, quiz_id: Optional[str] = None
    ) -> list[dict[str, Any]]:
        """List quiz attempts for user with populated `quiz` title/topic/difficulty."""
        user_oid = to_object_id(user_id, "user identifier")
        match_filter: dict[str, Any] = {"user": user_oid}
        if quiz_id:
            match_filter["quiz"] = to_object_id(quiz_id, "quiz identifier")

        pipeline = [
            {"$match": match_filter},
            {"$sort": {"createdAt": -1}},
            {
                "$lookup": {
                    "from": QUIZZES_COLLECTION,
                    "localField": "quiz",
                    "foreignField": "_id",
                    "as": "_quizRef",
                    "pipeline": [{"$project": {"_id": 1, "title": 1, "topic": 1, "difficulty": 1}}],
                }
            },
            {
                "$addFields": {
                    "quiz": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_quizRef"}, 0]},
                            "then": {"$arrayElemAt": ["$_quizRef", 0]},
                            "else": None,
                        }
                    }
                }
            },
            {"$project": {"_quizRef": 0}},
        ]
        cursor = await self._attempts_col().aggregate(pipeline)
        return await cursor.to_list(length=500)


quiz_repository = QuizRepository()
