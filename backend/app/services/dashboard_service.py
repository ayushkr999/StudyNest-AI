"""Business logic service for Learning Dashboard analytics."""

from typing import Any

from app.repositories.dashboard_repository import dashboard_repository
from app.utils.mongo_utils import serialize_doc


async def get_dashboard_analytics(user_id: str) -> dict[str, Any]:
    """Compile dashboard metrics, flashcard mastery, quiz performance, and recent activity."""
    agg = await dashboard_repository.get_user_dashboard_aggregates(user_id)

    status_counts = {"known": 0, "needs_revision": 0, "learning": 0}
    for row in agg["flashcardStats"]:
        status = row.get("_id")
        if status in status_counts:
            status_counts[status] = row.get("count", 0)

    total_cards = agg["totalCards"]
    known_cards = status_counts["known"]
    mastery_rate = round((known_cards / total_cards) * 100) if total_cards > 0 else 0

    average_score = 0
    weak_topics: list[str] = []
    seen_topics: set[str] = set()
    if agg["attemptStats"]:
        stat = agg["attemptStats"][0]
        avg_val = stat.get("avgPercentage")
        if avg_val is not None:
            average_score = round(avg_val)
        for topic_list in stat.get("weakTopicsNested") or []:
            if isinstance(topic_list, list):
                for topic in topic_list:
                    if topic and topic not in seen_topics:
                        seen_topics.add(topic)
                        weak_topics.append(topic)
                        if len(weak_topics) >= 5:
                            break
            if len(weak_topics) >= 5:
                break

    latest_career = agg.get("latestCareerAnalysis")
    latest_resume_score = (
        latest_career.get("overallMatchScore") if latest_career is not None else None
    )

    return {
        "metrics": {
            "totalNotes": agg["totalNotes"],
            "totalFolders": agg["totalFolders"],
            "totalDocuments": agg["totalDocuments"],
            "totalDecks": agg["totalDecks"],
            "totalCards": total_cards,
            "totalQuizzes": agg["totalQuizzes"],
            "totalAttempts": agg["totalAttempts"],
            "myRoomsCount": agg["myRoomsCount"],
            "averageScore": average_score,
            "masteryRate": mastery_rate,
            "totalCareerAnalyses": agg.get("totalCareerAnalyses", 0),
            "latestResumeMatchScore": latest_resume_score,
            "latestResumeJobTitle": (
                latest_career.get("jobTitle") if latest_career is not None else None
            ),
        },
        "latestCareerAnalysis": serialize_doc(latest_career) if latest_career else None,
        "flashcardBreakdown": {
            "known": known_cards,
            "needsRevision": status_counts["needs_revision"],
            "learning": status_counts["learning"],
        },
        "recentNotes": serialize_doc(agg["recentNotes"]),
        "recentDocuments": serialize_doc(agg["recentDocuments"]),
        "recentAttempts": serialize_doc(agg["recentAttempts"]),
        "weakTopics": weak_topics,
    }
