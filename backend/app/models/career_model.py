"""Career Analysis and Resume entity models for AI Career Assistant."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

CAREER_ANALYSES_COLLECTION = "career_analyses"
CAREER_RESUMES_COLLECTION = "career_resumes"


def build_resume_document(
    *,
    user_id: ObjectId,
    title: str,
    original_name: str,
    file_path: str,
    file_size: int,
    raw_text: str,
    extracted_profile: dict[str, Any],
    normalized_skills: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a MongoDB document for an uploaded and parsed PDF resume."""
    now = datetime.now(timezone.utc)
    return {
        "user": user_id,
        "title": title.strip() or original_name,
        "originalName": original_name,
        "filePath": file_path,
        "fileSize": file_size,
        "rawText": raw_text,
        "extractedProfile": extracted_profile,
        "normalizedSkills": normalized_skills,
        "createdAt": now,
        "updatedAt": now,
    }


def build_career_analysis_document(
    *,
    user_id: ObjectId,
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
    """Build a MongoDB document for the `career_analyses` collection."""
    now = datetime.now(timezone.utc)
    return {
        "user": user_id,
        "jobTitle": job_title.strip(),
        "companyName": company_name.strip(),
        "jobDescription": job_description.strip(),
        "resumeRef": resume_ref,
        "extractedResumeProfile": extracted_resume_profile,
        "extractedResumeSkills": extracted_resume_skills,
        "requiredJobSkills": required_job_skills,
        "preferredJobSkills": preferred_job_skills,
        "matchedSkills": matched_skills,
        "missingSkills": missing_skills,
        "partiallyMatchedSkills": partially_matched_skills,
        "overallMatchScore": overall_match_score,
        "scoringBreakdown": scoring_breakdown,
        "improvementSuggestions": improvement_suggestions,
        "missingKeywords": missing_keywords,
        "semanticSimilarity": semantic_similarity,
        "analyzedAt": now,
        "createdAt": now,
        "updatedAt": now,
    }
