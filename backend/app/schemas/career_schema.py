"""Pydantic schemas for AI Career Assistant (JD vs Resume Analysis)."""

from typing import Optional
from pydantic import BaseModel, Field


class CareerAnalyzeJsonRequest(BaseModel):
    """JSON request schema when analyzing against an existing uploaded resume."""

    jobTitle: str = Field(..., min_length=2, max_length=150)
    companyName: Optional[str] = Field(default="", max_length=150)
    jobDescription: str = Field(..., min_length=30, max_length=25000)
    resumeId: str = Field(..., min_length=1)


class StructuredResumeExtraction(BaseModel):
    """Structured LLM extraction of verified facts from resume text."""

    technicalSkills: list[str] = Field(default_factory=list)
    programmingLanguages: list[str] = Field(default_factory=list)
    frameworksAndLibraries: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    developerTools: list[str] = Field(default_factory=list)
    softSkills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    workExperience: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class StructuredJobExtraction(BaseModel):
    """Structured LLM extraction of mandatory/preferred requirements from JD."""

    mandatorySkills: list[str] = Field(default_factory=list)
    preferredSkills: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    experienceRequirements: list[str] = Field(default_factory=list)
    educationRequirements: list[str] = Field(default_factory=list)


class BulletImprovementItem(BaseModel):
    """Suggested improvement for an existing resume bullet or section."""

    targetSection: str = ""
    currentContext: str = ""
    suggestedRewrite: str = ""
    rationale: str = ""


class StructuredCareerSuggestions(BaseModel):
    """Structured LLM output for grounded, non-fabricating resume suggestions."""

    recommendedSkillsToLearn: list[str] = Field(default_factory=list)
    bulletPointImprovements: list[BulletImprovementItem] = Field(default_factory=list)
    missingKeywordSuggestions: list[str] = Field(default_factory=list)
    professionalSummaryImprovements: list[str] = Field(default_factory=list)
    relevantProjectRecommendations: list[str] = Field(default_factory=list)
    experienceFramingSuggestions: list[str] = Field(default_factory=list)
    weakAreas: list[str] = Field(default_factory=list)
