"""AI Career Assistant service: JD parsing, deterministic+semantic matching, and Groq coaching."""

import logging
import math
import re
from typing import Any, Optional
from fastapi import UploadFile

from app.ai.embeddings import embed_documents_batched, is_embeddings_configured
from app.ai.llm import invoke_structured_chain, is_groq_configured
from app.ai.prompts.career_prompts import (
    CAREER_IMPROVEMENT_PROMPT,
    JOB_EXTRACTION_PROMPT,
)
from app.repositories.career_repository import career_repository
from app.schemas.career_schema import (
    StructuredCareerSuggestions,
    StructuredJobExtraction,
)
from app.services import resume_service
from app.services.resume_service import (
    RELATED_SKILL_GROUPS,
    extract_skills_with_evidence,
    normalize_skill_name,
)
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc

logger = logging.getLogger("studynest.career_service")

_STOPWORDS = {
    "and", "the", "for", "with", "that", "this", "from", "have", "will", "your",
    "you", "are", "our", "work", "team", "role", "ability", "strong", "using",
    "build", "develop", "experience", "years", "required", "preferred", "skills",
    "knowledge", "understanding", "working", "plus", "good", "excellent", "must",
}


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two embedding vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def _lexical_similarity(text_a: str, text_b: str) -> float:
    """Fallback token Jaccard-weighted similarity when embedding API is unavailable."""
    tokens_a = {
        t for t in re.findall(r"[a-zA-Z0-9+#.]{3,}", text_a.lower()) if t not in _STOPWORDS
    }
    tokens_b = {
        t for t in re.findall(r"[a-zA-Z0-9+#.]{3,}", text_b.lower()) if t not in _STOPWORDS
    }
    if not tokens_a or not tokens_b:
        return 0.0
    overlap = len(tokens_a & tokens_b)
    return min(1.0, overlap / max(1, min(len(tokens_b), 40)))


async def _compute_semantic_relevance(resume_text: str, job_description: str) -> tuple[float, str]:
    """Compute semantic similarity using Sentence Transformers, falling back to lexical overlap."""
    if is_embeddings_configured():
        try:
            vectors = await embed_documents_batched(
                [resume_text[:8000], job_description[:8000]], batch_size=2
            )
            if len(vectors) == 2:
                sim = _cosine_similarity(vectors[0], vectors[1])
                return sim, "sentence-transformers"
        except Exception as exc:
            logger.warning("[CareerService] Sentence Transformers similarity fallback: %s", exc)

    return _lexical_similarity(resume_text, job_description), "lexical-fallback"


def _parse_jd_deterministic(job_description: str) -> dict[str, Any]:
    """Deterministically extract mandatory/preferred skills and keywords from JD text."""
    lines = [ln.strip() for ln in job_description.splitlines() if ln.strip()]
    preferred_lines: list[str] = []
    mandatory_lines: list[str] = []

    in_preferred = False
    for line in lines:
        low = line.lower()
        if any(
            cue in low
            for cue in ("preferred", "nice to have", "nice-to-have", "bonus", "plus:", "optional")
        ):
            in_preferred = True
            preferred_lines.append(line)
            continue
        if any(
            cue in low
            for cue in ("required", "requirements", "qualifications", "must have", "responsibilities")
        ):
            in_preferred = False

        if in_preferred:
            preferred_lines.append(line)
        else:
            mandatory_lines.append(line)

    mandatory_map = extract_skills_with_evidence("\n".join(mandatory_lines))
    preferred_map = extract_skills_with_evidence("\n".join(preferred_lines))

    # Avoid duplicating a skill in preferred if already mandatory
    for key in list(preferred_map.keys()):
        if key in mandatory_map:
            preferred_map.pop(key)

    # Extract domain keywords (capitalized phrases or technical terms)
    keywords: list[str] = []
    for k in list(mandatory_map.keys()) + list(preferred_map.keys()):
        if k not in keywords:
            keywords.append(k)

    exp_reqs = [
        ln for ln in lines if re.search(r"\b\d+\+?\s*(years?|yrs?)\b|experience", ln, re.I)
    ][:6]
    edu_reqs = [
        ln
        for ln in lines
        if re.search(r"\b(bachelor|master|b\.?tech|m\.?tech|b\.?s\.?|m\.?s\.?|degree|certification)\b", ln, re.I)
    ][:4]

    return {
        "mandatory": [
            {"name": v["name"], "category": v["category"]}
            for v in mandatory_map.values()
        ],
        "preferred": [
            {"name": v["name"], "category": v["category"]}
            for v in preferred_map.values()
        ],
        "keywords": keywords,
        "experienceRequirements": exp_reqs,
        "educationRequirements": edu_reqs,
    }


async def _extract_job_requirements(
    *, job_title: str, company_name: str, job_description: str
) -> dict[str, Any]:
    """Combine deterministic JD parsing with Groq structured extraction."""
    det = _parse_jd_deterministic(job_description)
    mandatory_dict: dict[str, dict[str, str]] = {
        s["name"].lower(): s for s in det["mandatory"]
    }
    preferred_dict: dict[str, dict[str, str]] = {
        s["name"].lower(): s for s in det["preferred"]
    }
    keywords: list[str] = list(det["keywords"])
    exp_reqs = list(det["experienceRequirements"])
    edu_reqs = list(det["educationRequirements"])

    if is_groq_configured():
        try:
            company_clause = f" at {company_name}" if company_name else ""
            llm_jd = await invoke_structured_chain(
                JOB_EXTRACTION_PROMPT,
                {
                    "job_title": job_title,
                    "company_clause": company_clause,
                    "job_description": job_description[:18000],
                },
                StructuredJobExtraction,
                temperature=0.1,
            )
            for raw in llm_jd.mandatorySkills:
                canon, cat = normalize_skill_name(raw)
                if canon and canon.lower() not in mandatory_dict:
                    mandatory_dict[canon.lower()] = {"name": canon, "category": cat}
                    preferred_dict.pop(canon.lower(), None)

            for raw in llm_jd.preferredSkills:
                canon, cat = normalize_skill_name(raw)
                if (
                    canon
                    and canon.lower() not in mandatory_dict
                    and canon.lower() not in preferred_dict
                ):
                    preferred_dict[canon.lower()] = {"name": canon, "category": cat}

            for kw in llm_jd.keywords:
                canon, _ = normalize_skill_name(kw)
                cleaned_kw = canon or kw.strip()
                if cleaned_kw and cleaned_kw.lower() not in {k.lower() for k in keywords}:
                    keywords.append(cleaned_kw)

            if llm_jd.experienceRequirements:
                exp_reqs = llm_jd.experienceRequirements[:6]
            if llm_jd.educationRequirements:
                edu_reqs = llm_jd.educationRequirements[:4]
        except Exception as exc:
            logger.warning("[CareerService] Groq JD extraction fallback: %s", exc)

    return {
        "mandatorySkills": list(mandatory_dict.values()),
        "preferredSkills": list(preferred_dict.values()),
        "keywords": keywords[:25],
        "experienceRequirements": exp_reqs,
        "educationRequirements": edu_reqs,
    }


def _find_related_resume_skills(
    target_skill: str, resume_skill_names: set[str]
) -> list[str]:
    """Identify related canonical skills on the resume for partial-match credit."""
    related: list[str] = []
    for group in RELATED_SKILL_GROUPS:
        if target_skill in group:
            for candidate in group:
                if candidate != target_skill and candidate in resume_skill_names:
                    if candidate not in related:
                        related.append(candidate)
    return related


def _build_deterministic_suggestions(
    *,
    job_title: str,
    missing_mandatory: list[dict[str, Any]],
    missing_preferred: list[dict[str, Any]],
    partial_skills: list[dict[str, Any]],
    missing_keywords: list[str],
    resume_profile: dict[str, Any],
) -> dict[str, Any]:
    """Build grounded, non-fabricating fallback suggestions when Groq is unavailable."""
    skills_to_learn = [s["name"] for s in missing_mandatory[:5]] + [
        s["name"] for s in missing_preferred[:3]
    ]
    projects = resume_profile.get("projects") or []
    experience = resume_profile.get("workExperience") or []

    bullet_improvements = []
    if projects:
        bullet_improvements.append(
            {
                "targetSection": "Projects",
                "currentContext": projects[0][:140],
                "suggestedRewrite": f"Highlight measurable impact, architecture choices, and relevant technologies used in '{projects[0][:80]}' that align with {job_title}.",
                "rationale": "Connects your verified project directly to the target role without adding unverified claims.",
            }
        )
    if experience:
        bullet_improvements.append(
            {
                "targetSection": "Work Experience",
                "currentContext": experience[0][:140],
                "suggestedRewrite": f"Emphasize concrete engineering deliverables and collaboration outcomes within '{experience[0][:80]}' (add your verified metrics where available).",
                "rationale": "Improves ATS clarity using your actual work history.",
            }
        )

    weak_areas = []
    if missing_mandatory:
        weak_areas.append(
            f"Missing {len(missing_mandatory)} mandatory skill(s): {', '.join(s['name'] for s in missing_mandatory[:5])}."
        )
    if partial_skills:
        weak_areas.append(
            f"{len(partial_skills)} skill(s) have adjacent experience ({', '.join(p['skill'] for p in partial_skills[:3])}) that can be strengthened."
        )
    if not projects:
        weak_areas.append("No dedicated Projects section detected in the resume.")

    return {
        "recommendedSkillsToLearn": skills_to_learn,
        "bulletPointImprovements": bullet_improvements,
        "missingKeywordSuggestions": missing_keywords[:10],
        "professionalSummaryImprovements": [
            f"Tailor your professional summary to spotlight your verified strengths relevant to {job_title}."
        ],
        "relevantProjectRecommendations": [
            f"Keep and prominently feature verified project: {p[:120]}" for p in projects[:3]
        ],
        "experienceFramingSuggestions": [
            "Quantify outcomes in your existing experience bullets using real metrics you have achieved."
        ],
        "weakAreas": weak_areas,
        "source": "deterministic-grounded",
    }


async def analyze_job_vs_resume(
    *,
    user_id: str,
    job_title: str,
    company_name: str,
    job_description: str,
    file: Optional[UploadFile] = None,
    resume_id: Optional[str] = None,
) -> dict[str, Any]:
    """Run complete JD vs Resume extraction, matching, scoring, and Groq coaching."""
    clean_title = (job_title or "").strip()
    clean_company = (company_name or "").strip()
    clean_jd = (job_description or "").strip()

    if len(clean_title) < 2:
        raise ApiError(400, "Please provide a valid job title.")
    if len(clean_jd) < 30:
        raise ApiError(400, "Please paste a complete job description (at least 30 characters).")

    if file is not None and getattr(file, "filename", None):
        resume_doc = await resume_service.save_and_parse_resume(
            user_id=user_id,
            file=file,
            title=None,
        )
    elif resume_id:
        resume_doc = await resume_service.get_resume_for_analysis(resume_id, user_id)
    else:
        raise ApiError(400, "Please upload a PDF resume or select an existing uploaded resume.")

    resume_text = resume_doc.get("rawText", "")
    resume_profile = resume_doc.get("extractedProfile") or {}
    resume_skills = resume_doc.get("normalizedSkills") or []
    resume_skill_map: dict[str, dict[str, Any]] = {
        s["name"].lower(): s for s in resume_skills if s.get("name")
    }
    resume_canonical_set = {s["name"] for s in resume_skills if s.get("name")}

    # 1. Extract JD requirements
    jd_reqs = await _extract_job_requirements(
        job_title=clean_title,
        company_name=clean_company,
        job_description=clean_jd,
    )
    required_skills = jd_reqs["mandatorySkills"]
    preferred_skills = jd_reqs["preferredSkills"]

    # 2. Match Mandatory & Preferred Skills (alias-normalized + partial cluster match)
    matched_skills: list[dict[str, Any]] = []
    matched_seen: set[str] = set()
    missing_mandatory: list[dict[str, Any]] = []
    missing_preferred: list[dict[str, Any]] = []
    partially_matched: list[dict[str, Any]] = []

    req_points_earned = 0.0
    for req in required_skills:
        name = req["name"]
        key = name.lower()
        if key in resume_skill_map:
            r_skill = resume_skill_map[key]
            req_points_earned += 1.0
            if key not in matched_seen:
                matched_seen.add(key)
                matched_skills.append(
                    {
                        "skill": name,
                        "category": r_skill.get("category", req["category"]),
                        "importance": "mandatory",
                        "evidence": r_skill.get("evidence", "Present in resume"),
                    }
                )
        else:
            related = _find_related_resume_skills(name, resume_canonical_set)
            if related:
                req_points_earned += 0.5
                partially_matched.append(
                    {
                        "skill": name,
                        "category": req["category"],
                        "importance": "mandatory",
                        "relatedResumeSkills": related,
                        "reason": f"Related experience found via {', '.join(related)}",
                    }
                )
            else:
                missing_mandatory.append({"name": name, "category": req["category"]})

    pref_points_earned = 0.0
    for pref in preferred_skills:
        name = pref["name"]
        key = name.lower()
        if key in resume_skill_map:
            r_skill = resume_skill_map[key]
            pref_points_earned += 1.0
            if key not in matched_seen:
                matched_seen.add(key)
                matched_skills.append(
                    {
                        "skill": name,
                        "category": r_skill.get("category", pref["category"]),
                        "importance": "preferred",
                        "evidence": r_skill.get("evidence", "Present in resume"),
                    }
                )
        else:
            related = _find_related_resume_skills(name, resume_canonical_set)
            if related:
                pref_points_earned += 0.5
                partially_matched.append(
                    {
                        "skill": name,
                        "category": pref["category"],
                        "importance": "preferred",
                        "relatedResumeSkills": related,
                        "reason": f"Related experience found via {', '.join(related)}",
                    }
                )
            else:
                missing_preferred.append({"name": name, "category": pref["category"]})

    # Missing keywords check (respecting normalized skill aliases)
    resume_lower = resume_text.lower()
    missing_keywords: list[str] = []
    for kw in jd_reqs["keywords"]:
        canon_kw, _ = normalize_skill_name(kw)
        if canon_kw.lower() in resume_skill_map:
            continue
        if re.search(rf"(?<![A-Za-z0-9_]){re.escape(kw.lower())}(?![A-Za-z0-9_])", resume_lower):
            continue
        if kw not in missing_keywords:
            missing_keywords.append(kw)

    # 3. Semantic Relevance via Sentence Transformers (or lexical fallback)
    raw_similarity, similarity_method = await _compute_semantic_relevance(
        resume_text, clean_jd
    )
    if similarity_method == "sentence-transformers":
        semantic_ratio = max(0.0, min(1.0, (raw_similarity - 0.15) / 0.65))
    else:
        semantic_ratio = max(0.0, min(1.0, raw_similarity))

    # 4. Deterministic Weighted Score Breakdown
    has_req = len(required_skills) > 0
    has_pref = len(preferred_skills) > 0

    req_weight = 45.0 if has_pref else 55.0
    pref_weight = 15.0 if has_pref else 0.0
    sem_weight = 15.0 if has_pref else 20.0
    proj_weight = 10.0
    exp_weight = 10.0
    edu_weight = 5.0

    req_ratio = (req_points_earned / len(required_skills)) if has_req else semantic_ratio
    pref_ratio = (pref_points_earned / len(preferred_skills)) if has_pref else 0.0

    projects = resume_profile.get("projects") or []
    if projects:
        proj_text = " ".join(projects).lower()
        proj_hits = sum(
            1 for s in required_skills if s["name"].lower() in proj_text
        )
        proj_ratio = min(1.0, 0.5 + 0.5 * (proj_hits / max(1, min(len(required_skills), 4))))
    else:
        proj_ratio = 0.0

    experience = resume_profile.get("workExperience") or []
    exp_ratio = 1.0 if experience else (0.35 if projects else 0.0)

    education = resume_profile.get("education") or []
    certs = resume_profile.get("certifications") or []
    edu_ratio = 1.0 if (education or certs) else 0.0

    components = [
        {
            "key": "requiredSkills",
            "label": "Required Technical Skills",
            "weight": req_weight,
            "earnedPoints": round(req_weight * req_ratio, 1),
            "maxPoints": req_weight,
            "percentage": round(req_ratio * 100),
            "details": (
                f"{int(req_points_earned)}/{len(required_skills)} exact/partial required skills matched"
                if has_req
                else "Evaluated via overall technical keyword relevance"
            ),
        },
        {
            "key": "preferredSkills",
            "label": "Preferred Technical Skills",
            "weight": pref_weight,
            "earnedPoints": round(pref_weight * pref_ratio, 1),
            "maxPoints": pref_weight,
            "percentage": round(pref_ratio * 100) if has_pref else 100,
            "details": (
                f"{int(pref_points_earned)}/{len(preferred_skills)} preferred skills matched"
                if has_pref
                else "No separate preferred skills specified; weight reallocated"
            ),
        },
        {
            "key": "semanticRelevance",
            "label": "Semantic Relevance",
            "weight": sem_weight,
            "earnedPoints": round(sem_weight * semantic_ratio, 1),
            "maxPoints": sem_weight,
            "percentage": round(semantic_ratio * 100),
            "details": f"Computed via {similarity_method} (raw score: {raw_similarity:.2f})",
        },
        {
            "key": "projects",
            "label": "Projects & Practical Evidence",
            "weight": proj_weight,
            "earnedPoints": round(proj_weight * proj_ratio, 1),
            "maxPoints": proj_weight,
            "percentage": round(proj_ratio * 100),
            "details": f"{len(projects)} verified project item(s) detected in resume",
        },
        {
            "key": "experience",
            "label": "Relevant Work Experience",
            "weight": exp_weight,
            "earnedPoints": round(exp_weight * exp_ratio, 1),
            "maxPoints": exp_weight,
            "percentage": round(exp_ratio * 100),
            "details": f"{len(experience)} verified experience entry/entries detected",
        },
        {
            "key": "education",
            "label": "Education & Certifications",
            "weight": edu_weight,
            "earnedPoints": round(edu_weight * edu_ratio, 1),
            "maxPoints": edu_weight,
            "percentage": round(edu_ratio * 100),
            "details": f"{len(education)} education & {len(certs)} certification item(s) detected",
        },
    ]

    overall_score = max(
        0, min(100, round(sum(c["earnedPoints"] for c in components)))
    )
    scoring_breakdown = {
        "overallScore": overall_score,
        "method": "deterministic-plus-semantic",
        "similarityMethod": similarity_method,
        "components": components,
    }

    # 5. Groq Non-Fabricating Improvement Suggestions
    suggestions = _build_deterministic_suggestions(
        job_title=clean_title,
        missing_mandatory=missing_mandatory,
        missing_preferred=missing_preferred,
        partial_skills=partially_matched,
        missing_keywords=missing_keywords,
        resume_profile=resume_profile,
    )

    if is_groq_configured():
        try:
            company_clause = f" at {clean_company}" if clean_company else ""
            ai_suggestions = await invoke_structured_chain(
                CAREER_IMPROVEMENT_PROMPT,
                {
                    "job_title": clean_title,
                    "company_clause": company_clause,
                    "overall_score": overall_score,
                    "verified_projects": "; ".join(projects[:5]) or "None listed",
                    "verified_experience": "; ".join(experience[:5]) or "None listed",
                    "verified_education": "; ".join(education[:3]) or "None listed",
                    "verified_certifications": "; ".join(certs[:3]) or "None listed",
                    "matched_skills": ", ".join(m["skill"] for m in matched_skills) or "None",
                    "missing_mandatory": ", ".join(s["name"] for s in missing_mandatory) or "None",
                    "missing_preferred": ", ".join(s["name"] for s in missing_preferred) or "None",
                    "partial_skills": ", ".join(p["skill"] for p in partially_matched) or "None",
                    "missing_keywords": ", ".join(missing_keywords[:12]) or "None",
                    "resume_excerpt": resume_text[:8000],
                },
                StructuredCareerSuggestions,
                temperature=0.3,
            )
            suggestions = {
                **ai_suggestions.model_dump(),
                "source": "groq-grounded",
            }
        except Exception as exc:
            logger.warning("[CareerService] Groq suggestions fallback: %s", exc)

    missing_skills_obj = {
        "mandatory": missing_mandatory,
        "preferred": missing_preferred,
    }
    resume_ref = {
        "resumeId": str(resume_doc["_id"]),
        "title": resume_doc.get("title", ""),
        "originalName": resume_doc.get("originalName", ""),
    }

    saved = await career_repository.create_analysis(
        user_id=user_id,
        job_title=clean_title,
        company_name=clean_company,
        job_description=clean_jd,
        resume_ref=resume_ref,
        extracted_resume_profile=resume_profile,
        extracted_resume_skills=resume_skills,
        required_job_skills=required_skills,
        preferred_job_skills=preferred_skills,
        matched_skills=matched_skills,
        missing_skills=missing_skills_obj,
        partially_matched_skills=partially_matched,
        overall_match_score=overall_score,
        scoring_breakdown=scoring_breakdown,
        improvement_suggestions=suggestions,
        missing_keywords=missing_keywords,
        semantic_similarity=round(raw_similarity, 4),
    )
    return serialize_doc(saved)


async def get_career_history(user_id: str) -> list[dict[str, Any]]:
    """List user's saved JD vs Resume analyses."""
    rows = await career_repository.find_analyses_by_user(user_id)
    return serialize_doc(rows)


async def get_career_analysis_by_id(
    user_id: str, analysis_id: str
) -> dict[str, Any]:
    """Fetch a single career analysis owned by user."""
    doc = await career_repository.find_analysis_by_id_and_user(analysis_id, user_id)
    if not doc:
        raise ApiError(404, "Career analysis not found.")
    return serialize_doc(doc)


async def delete_career_analysis(user_id: str, analysis_id: str) -> bool:
    """Delete a career analysis owned by user."""
    deleted = await career_repository.delete_analysis(analysis_id, user_id)
    if not deleted:
        raise ApiError(404, "Career analysis not found.")
    return True
