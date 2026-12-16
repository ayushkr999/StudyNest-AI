"""MongoDB repository for CareerAnalysis and Resume collections."""

import logging
from typing import Any, Optional
from pymongo import ASCENDING, DESCENDING

from app.config.database import get_database, is_db_connected
from app.models.career_model import (
    CAREER_ANALYSES_COLLECTION,
    CAREER_RESUMES_COLLECTION,
    build_career_analysis_document,
    build_resume_document,
)
from app.utils.mongo_utils import to_object_id

logger = logging.getLogger("studynest.career_repository")


class CareerRepository:
    """Data access layer for `career_analyses` and `career_resumes` collections."""

    @staticmethod
    def _analyses_col():
        return get_database()[CAREER_ANALYSES_COLLECTION]

    @staticmethod
    def _resumes_col():
        return get_database()[CAREER_RESUMES_COLLECTION]

    async def ensure_indexes(self) -> None:
        """Ensure non-destructive indexes on career collections."""
        if not is_db_connected():
            return
        try:
            await self._analyses_col().create_index(
                [("user", ASCENDING), ("analyzedAt", DESCENDING)], background=True
            )
            await self._resumes_col().create_index(
                [("user", ASCENDING), ("createdAt", DESCENDING)], background=True
            )
        except Exception as exc:
            logger.warning("[CareerRepository] Index creation skipped: %s", exc)

    async def create_resume(
        self,
        *,
        user_id: str,
        title: str,
        original_name: str,
        file_path: str,
        file_size: int,
        raw_text: str,
        extracted_profile: dict[str, Any],
        normalized_skills: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Insert a parsed resume record."""
        user_oid = to_object_id(user_id, "user identifier")
        doc = build_resume_document(
            user_id=user_oid,
            title=title,
            original_name=original_name,
            file_path=file_path,
            file_size=file_size,
            raw_text=raw_text,
            extracted_profile=extracted_profile,
            normalized_skills=normalized_skills,
        )
        result = await self._resumes_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_resumes_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List saved resumes for user (omitting heavy rawText)."""
        user_oid = to_object_id(user_id, "user identifier")
        cursor = (
            self._resumes_col()
            .find({"user": user_oid}, projection={"rawText": 0})
            .sort("createdAt", DESCENDING)
        )
        return await cursor.to_list(length=100)

    async def find_resume_by_id_and_user(
        self, resume_id: str, user_id: str
    ) -> Optional[dict[str, Any]]:
        """Fetch a single saved resume owned by user."""
        resume_oid = to_object_id(resume_id, "resume identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._resumes_col().find_one({"_id": resume_oid, "user": user_oid})

    async def delete_resume(self, resume_id: str, user_id: str) -> Optional[dict[str, Any]]:
        """Delete a saved resume owned by user."""
        resume_oid = to_object_id(resume_id, "resume identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._resumes_col().find_one_and_delete(
            {"_id": resume_oid, "user": user_oid}
        )

    async def create_analysis(
        self,
        *,
        user_id: str,
        job_title: str,
        company_name: str,
        job_description: str,
        resume_ref: dict[str, Any],
        extracted_resume_profile: dict[str, Any],
        extracted_resume_skills: list[dict[str, Any]],
        required_job_skills: list[dict[str, Any]],
        preferred_job_skills: list[dict[str, Any]],
        matched_skills: list[dict[str, Any]],
        missing_skills: dict[str, Any],
        partially_matched_skills: list[dict[str, Any]],
        overall_match_score: int,
        scoring_breakdown: dict[str, Any],
        improvement_suggestions: dict[str, Any],
        missing_keywords: list[str],
        semantic_similarity: Optional[float] = None,
    ) -> dict[str, Any]:
        """Insert a career analysis record into `career_analyses`."""
        user_oid = to_object_id(user_id, "user identifier")
        doc = build_career_analysis_document(
            user_id=user_oid,
            job_title=job_title,
            company_name=company_name,
            job_description=job_description,
            resume_ref=resume_ref,
            extracted_resume_profile=extracted_resume_profile,
            extracted_resume_skills=extracted_resume_skills,
            required_job_skills=required_job_skills,
            preferred_job_skills=preferred_job_skills,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            partially_matched_skills=partially_matched_skills,
            overall_match_score=overall_match_score,
            scoring_breakdown=scoring_breakdown,
            improvement_suggestions=improvement_suggestions,
            missing_keywords=missing_keywords,
            semantic_similarity=semantic_similarity,
        )
        result = await self._analyses_col().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_analyses_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List career analysis history for user sorted newest first."""
        user_oid = to_object_id(user_id, "user identifier")
        cursor = (
            self._analyses_col()
            .find(
                {"user": user_oid},
                projection={
                    "jobTitle": 1,
                    "companyName": 1,
                    "resumeRef": 1,
                    "overallMatchScore": 1,
                    "matchedSkills": 1,
                    "missingSkills": 1,
                    "analyzedAt": 1,
                    "createdAt": 1,
                },
            )
            .sort("analyzedAt", DESCENDING)
        )
        return await cursor.to_list(length=200)

    async def find_analysis_by_id_and_user(
        self, analysis_id: str, user_id: str
    ) -> Optional[dict[str, Any]]:
        """Fetch a single career analysis owned by user."""
        analysis_oid = to_object_id(analysis_id, "analysis identifier")
        user_oid = to_object_id(user_id, "user identifier")
        return await self._analyses_col().find_one({"_id": analysis_oid, "user": user_oid})

    async def delete_analysis(self, analysis_id: str, user_id: str) -> bool:
        """Delete a career analysis owned by user."""
        analysis_oid = to_object_id(analysis_id, "analysis identifier")
        user_oid = to_object_id(user_id, "user identifier")
        result = await self._analyses_col().delete_one(
            {"_id": analysis_oid, "user": user_oid}
        )
        return result.deleted_count > 0


career_repository = CareerRepository()
