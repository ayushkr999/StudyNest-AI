"""MongoDB repository for Learning Dashboard cross-collection aggregations."""

import asyncio
from typing import Any

from app.config.database import get_database
from app.models.career_model import CAREER_ANALYSES_COLLECTION
from app.models.folder_model import FOLDERS_COLLECTION
from app.models.note_model import NOTES_COLLECTION
from app.utils.mongo_utils import to_object_id


class DashboardRepository:
    """Read-only aggregation queries across StudyNest AI collections."""

    async def get_user_dashboard_aggregates(self, user_id: str) -> dict[str, Any]:
        """Execute parallel counts, recent lookups, and aggregation pipelines."""
        db = get_database()
        user_oid = to_object_id(user_id, "user identifier")

        notes_col = db[NOTES_COLLECTION]
        folders_col = db[FOLDERS_COLLECTION]
        docs_col = db["documents"]
        decks_col = db["flashcarddecks"]
        cards_col = db["flashcards"]
        quizzes_col = db["quizzes"]
        attempts_col = db["quizattempts"]
        rooms_col = db["studyrooms"]
        career_col = db[CAREER_ANALYSES_COLLECTION]

        recent_notes_pipeline = [
            {"$match": {"user": user_oid, "isArchived": {"$ne": True}}},
            {"$sort": {"updatedAt": -1}},
            {"$limit": 5},
            {
                "$lookup": {
                    "from": FOLDERS_COLLECTION,
                    "localField": "folder",
                    "foreignField": "_id",
                    "as": "_folderDoc",
                    "pipeline": [{"$project": {"_id": 1, "name": 1, "color": 1}}],
                }
            },
            {
                "$addFields": {
                    "folder": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_folderDoc"}, 0]},
                            "then": {"$arrayElemAt": ["$_folderDoc", 0]},
                            "else": None,
                        }
                    }
                }
            },
            {"$project": {"_folderDoc": 0}},
        ]

        recent_attempts_pipeline = [
            {"$match": {"user": user_oid}},
            {"$sort": {"createdAt": -1}},
            {"$limit": 5},
            {
                "$lookup": {
                    "from": "quizzes",
                    "localField": "quiz",
                    "foreignField": "_id",
                    "as": "_quizDoc",
                    "pipeline": [{"$project": {"_id": 1, "title": 1, "difficulty": 1}}],
                }
            },
            {
                "$addFields": {
                    "quiz": {
                        "$cond": {
                            "if": {"$gt": [{"$size": "$_quizDoc"}, 0]},
                            "then": {"$arrayElemAt": ["$_quizDoc", 0]},
                            "else": None,
                        }
                    }
                }
            },
            {"$project": {"_quizDoc": 0}},
        ]

        flashcard_stats_pipeline = [
            {"$match": {"user": user_oid}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]

        attempt_stats_pipeline = [
            {"$match": {"user": user_oid}},
            {
                "$group": {
                    "_id": None,
                    "avgPercentage": {"$avg": "$percentage"},
                    "weakTopicsNested": {"$push": "$weakTopics"},
                }
            },
        ]

        (
            total_notes,
            total_folders,
            total_documents,
            total_decks,
            total_cards,
            total_quizzes,
            total_attempts,
            my_rooms_count,
            recent_notes,
            recent_documents,
            recent_attempts,
            flashcard_stats,
            attempt_stats,
            total_career_analyses,
            latest_career_analysis,
        ) = await asyncio.gather(
            notes_col.count_documents({"user": user_oid, "isArchived": {"$ne": True}}),
            folders_col.count_documents({"user": user_oid}),
            docs_col.count_documents({"user": user_oid}),
            decks_col.count_documents({"user": user_oid}),
            cards_col.count_documents({"user": user_oid}),
            quizzes_col.count_documents({"user": user_oid}),
            attempts_col.count_documents({"user": user_oid}),
            rooms_col.count_documents({"members.user": user_oid, "active": True}),
            self._aggregate_list(notes_col, recent_notes_pipeline, 5),
            docs_col.find({"user": user_oid}).sort("createdAt", -1).limit(5).to_list(length=5),
            self._aggregate_list(attempts_col, recent_attempts_pipeline, 5),
            self._aggregate_list(cards_col, flashcard_stats_pipeline, 10),
            self._aggregate_list(attempts_col, attempt_stats_pipeline, 1),
            career_col.count_documents({"user": user_oid}),
            career_col.find_one(
                {"user": user_oid},
                projection={
                    "jobTitle": 1,
                    "companyName": 1,
                    "overallMatchScore": 1,
                    "analyzedAt": 1,
                    "createdAt": 1,
                },
                sort=[("analyzedAt", -1), ("createdAt", -1)],
            ),
        )

        return {
            "totalNotes": total_notes,
            "totalFolders": total_folders,
            "totalDocuments": total_documents,
            "totalDecks": total_decks,
            "totalCards": total_cards,
            "totalQuizzes": total_quizzes,
            "totalAttempts": total_attempts,
            "myRoomsCount": my_rooms_count,
            "totalCareerAnalyses": total_career_analyses,
            "latestCareerAnalysis": latest_career_analysis,
            "recentNotes": recent_notes,
            "recentDocuments": recent_documents,
            "recentAttempts": recent_attempts,
            "flashcardStats": flashcard_stats,
            "attemptStats": attempt_stats,
        }

    @staticmethod
    async def _aggregate_list(collection, pipeline: list[dict[str, Any]], length: int) -> list[dict[str, Any]]:
        cursor = await collection.aggregate(pipeline)
        return await cursor.to_list(length=length)


dashboard_repository = DashboardRepository()
