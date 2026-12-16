"""Resume PDF extraction, deterministic skill normalization, and profile parsing service."""

import asyncio
import logging
import re
from pathlib import Path
from typing import Any
from fastapi import UploadFile

from app.ai.llm import invoke_structured_chain, is_groq_configured
from app.ai.prompts.career_prompts import RESUME_EXTRACTION_PROMPT
from app.repositories.career_repository import career_repository
from app.schemas.career_schema import StructuredResumeExtraction
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc
from app.utils.pdf_utils import extract_pdf_pages_sync, validate_and_save_pdf

logger = logging.getLogger("studynest.resume_service")

# Canonical skill definitions: canonical_name -> (category, aliases)
SKILL_TAXONOMY: dict[str, tuple[str, list[str]]] = {
    # Programming Languages
    "Python": ("Programming Languages", ["python", "py", "python3"]),
    "JavaScript": ("Programming Languages", ["javascript", "js", "ecmascript", "es6", "es2015+"]),
    "TypeScript": ("Programming Languages", ["typescript", "ts"]),
    "Java": ("Programming Languages", ["java", "jdk", "core java"]),
    "C++": ("Programming Languages", ["c++", "cpp"]),
    "C#": ("Programming Languages", ["c#", "csharp", "c sharp"]),
    "C": ("Programming Languages", ["c language", "ansi c"]),
    "Go": ("Programming Languages", ["golang", "go lang"]),
    "Rust": ("Programming Languages", ["rust", "rustlang"]),
    "SQL": ("Programming Languages", ["sql", "t-sql", "pl/sql"]),
    "HTML": ("Programming Languages", ["html", "html5"]),
    "CSS": ("Programming Languages", ["css", "css3"]),
    "Bash": ("Programming Languages", ["bash", "shell scripting", "sh"]),
    # Frameworks & Libraries
    "React": ("Frameworks & Libraries", ["react", "reactjs", "react.js", "react 18", "react 19"]),
    "Next.js": ("Frameworks & Libraries", ["next.js", "nextjs", "next"]),
    "Redux": ("Frameworks & Libraries", ["redux", "redux toolkit", "rtk"]),
    "Node.js": ("Frameworks & Libraries", ["node.js", "nodejs", "node"]),
    "Express.js": ("Frameworks & Libraries", ["express", "expressjs", "express.js"]),
    "FastAPI": ("Frameworks & Libraries", ["fastapi", "fast api"]),
    "Django": ("Frameworks & Libraries", ["django", "drf", "django rest framework"]),
    "Flask": ("Frameworks & Libraries", ["flask"]),
    "Spring Boot": ("Frameworks & Libraries", ["spring boot", "springboot", "spring"]),
    "Tailwind CSS": ("Frameworks & Libraries", ["tailwind", "tailwindcss", "tailwind css"]),
    "Bootstrap": ("Frameworks & Libraries", ["bootstrap"]),
    "LangChain": ("Frameworks & Libraries", ["langchain", "langchain python", "langchain.js"]),
    "PyTorch": ("Frameworks & Libraries", ["pytorch", "torch"]),
    "TensorFlow": ("Frameworks & Libraries", ["tensorflow", "tf"]),
    "Scikit-learn": ("Frameworks & Libraries", ["scikit-learn", "sklearn"]),
    "Pandas": ("Frameworks & Libraries", ["pandas"]),
    "NumPy": ("Frameworks & Libraries", ["numpy"]),
    "GraphQL": ("Frameworks & Libraries", ["graphql"]),
    "Socket.IO": ("Frameworks & Libraries", ["socket.io", "socketio"]),
    "WebSockets": ("Frameworks & Libraries", ["websocket", "websockets", "ws"]),
    "REST API": ("Frameworks & Libraries", ["rest", "rest api", "rest apis", "restful", "restful api", "restful apis"]),
    "JWT": ("Frameworks & Libraries", ["jwt", "json web token", "json web tokens"]),
    "Pydantic": ("Frameworks & Libraries", ["pydantic"]),
    # Databases
    "MongoDB": ("Databases", ["mongodb", "mongo", "mongo db", "mongodb atlas", "mongoose"]),
    "PostgreSQL": ("Databases", ["postgresql", "postgres", "psql"]),
    "MySQL": ("Databases", ["mysql"]),
    "Redis": ("Databases", ["redis"]),
    "SQLite": ("Databases", ["sqlite"]),
    "Qdrant": ("Databases", ["qdrant", "qdrant cloud"]),
    "Pinecone": ("Databases", ["pinecone"]),
    "Elasticsearch": ("Databases", ["elasticsearch", "elastic search"]),
    "Firebase": ("Databases", ["firebase", "firestore"]),
    # Developer Tools & Cloud
    "Git": ("Developer Tools", ["git"]),
    "GitHub": ("Developer Tools", ["github", "github actions"]),
    "Docker": ("Developer Tools", ["docker", "dockerfile", "docker compose", "docker-compose"]),
    "Kubernetes": ("Developer Tools", ["kubernetes", "k8s"]),
    "AWS": ("Developer Tools", ["aws", "amazon web services", "ec2", "s3", "lambda"]),
    "Google Cloud": ("Developer Tools", ["gcp", "google cloud", "google cloud platform"]),
    "Azure": ("Developer Tools", ["azure", "microsoft azure"]),
    "Vercel": ("Developer Tools", ["vercel"]),
    "Render": ("Developer Tools", ["render"]),
    "CI/CD": ("Developer Tools", ["ci/cd", "ci cd", "cicd"]),
    "Linux": ("Developer Tools", ["linux", "ubuntu"]),
    "Pytest": ("Developer Tools", ["pytest"]),
    "Jest": ("Developer Tools", ["jest"]),
    "Vite": ("Developer Tools", ["vite", "vitejs"]),
    "Postman": ("Developer Tools", ["postman"]),
    # AI / CS Concepts
    "Machine Learning": ("Technical Skills", ["machine learning", "ml"]),
    "Deep Learning": ("Technical Skills", ["deep learning", "dl"]),
    "Natural Language Processing": ("Technical Skills", ["nlp", "natural language processing"]),
    "Generative AI": ("Technical Skills", ["generative ai", "genai", "gen ai", "llm", "llms", "large language models"]),
    "RAG": ("Technical Skills", ["rag", "retrieval-augmented generation", "retrieval augmented generation"]),
    "Vector Databases": ("Technical Skills", ["vector database", "vector databases", "vector db", "embeddings"]),
    "Microservices": ("Technical Skills", ["microservices", "microservice architecture"]),
    "System Design": ("Technical Skills", ["system design", "distributed systems"]),
    "Data Structures & Algorithms": ("Technical Skills", ["data structures", "algorithms", "dsa"]),
    "OAuth": ("Technical Skills", ["oauth", "oauth2", "oauth 2.0"]),
    # Soft Skills
    "Communication": ("Soft Skills", ["communication", "written communication", "verbal communication"]),
    "Leadership": ("Soft Skills", ["leadership", "team leadership", "mentoring"]),
    "Problem Solving": ("Soft Skills", ["problem solving", "problem-solving", "analytical thinking"]),
    "Teamwork": ("Soft Skills", ["teamwork", "collaboration", "cross-functional collaboration"]),
    "Agile": ("Soft Skills", ["agile", "scrum", "kanban"]),
}

# Build reverse alias lookup: normalized lowercase alias -> (canonical, category)
ALIAS_TO_CANONICAL: dict[str, tuple[str, str]] = {}
for _canon, (_cat, _aliases) in SKILL_TAXONOMY.items():
    ALIAS_TO_CANONICAL[_canon.lower()] = (_canon, _cat)
    for _alias in _aliases:
        ALIAS_TO_CANONICAL[_alias.lower()] = (_canon, _cat)

# Related skill clusters for partial-match detection
RELATED_SKILL_GROUPS: list[set[str]] = [
    {"React", "Next.js", "Redux"},
    {"Node.js", "Express.js"},
    {"FastAPI", "Flask", "Django"},
    {"Python", "FastAPI", "Django", "Flask"},
    {"JavaScript", "TypeScript", "Node.js", "React"},
    {"MongoDB", "PostgreSQL", "MySQL", "SQLite", "SQL"},
    {"PostgreSQL", "MySQL", "SQL"},
    {"Qdrant", "Pinecone", "Vector Databases", "RAG"},
    {"LangChain", "Generative AI", "RAG"},
    {"AWS", "Google Cloud", "Azure"},
    {"Docker", "Kubernetes", "CI/CD"},
    {"Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "Scikit-learn"},
    {"REST API", "GraphQL", "FastAPI", "Express.js"},
]


def normalize_skill_name(raw_skill: str) -> tuple[str, str]:
    """Normalize a raw skill or alias to `(canonical_name, category)`."""
    cleaned = re.sub(r"\s+", " ", (raw_skill or "").strip())
    if not cleaned:
        return ("", "Technical Skills")

    key = cleaned.lower()
    if key in ALIAS_TO_CANONICAL:
        return ALIAS_TO_CANONICAL[key]

    # Try stripping parenthetical notes or punctuation suffixes
    stripped = re.sub(r"\s*\([^)]*\)\s*", "", key).strip(" .,-")
    if stripped in ALIAS_TO_CANONICAL:
        return ALIAS_TO_CANONICAL[stripped]

    # Fall back to cleaned display capitalization
    return (cleaned, "Technical Skills")


def _compile_alias_pattern(alias: str) -> re.Pattern[str]:
    """Build a token-boundary regex safe for symbols like C++, C#, .js, CI/CD."""
    escaped = re.escape(alias)
    return re.compile(rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])", re.IGNORECASE)


_COMPILED_PATTERNS: list[tuple[str, str, str, re.Pattern[str]]] = []
for _canon, (_cat, _aliases) in SKILL_TAXONOMY.items():
    for _alias in sorted(set([_canon.lower(), *_aliases]), key=len, reverse=True):
        # Skip single-letter ambiguous tokens unless paired (handled by explicit aliases like "c language")
        if len(_alias) == 1 and _alias.isalpha():
            continue
        _COMPILED_PATTERNS.append((_canon, _cat, _alias, _compile_alias_pattern(_alias)))


def extract_skills_with_evidence(text: str) -> dict[str, dict[str, Any]]:
    """Deterministically detect canonical skills and capture resume/JD evidence snippets."""
    if not text:
        return {}

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    found: dict[str, dict[str, Any]] = {}

    for canonical, category, alias, pattern in _COMPILED_PATTERNS:
        if canonical in found:
            continue
        match = pattern.search(text)
        if not match:
            continue

        evidence = ""
        for line in lines:
            if pattern.search(line):
                evidence = line[:200]
                break
        if not evidence:
            start = max(0, match.start() - 60)
            end = min(len(text), match.end() + 60)
            evidence = text[start:end].replace("\n", " ").strip()

        found[canonical] = {
            "name": canonical,
            "category": category,
            "matchedAlias": match.group(0),
            "evidence": evidence,
        }

    return found


def _extract_section_lines(text: str, headings: tuple[str, ...]) -> list[str]:
    """Heuristically extract lines under matching resume section headings."""
    lines = [ln.strip() for ln in text.splitlines()]
    captured: list[str] = []
    in_section = False
    stop_headings = (
        "skills", "technical skills", "education", "experience", "work experience",
        "projects", "certifications", "summary", "objective", "achievements",
    )

    for line in lines:
        low = line.lower().strip(": ")
        if any(low == h or low.startswith(h + ":") for h in headings):
            in_section = True
            continue
        if in_section:
            if any(low == s or low.startswith(s + ":") for s in stop_headings) and not any(
                low == h or low.startswith(h + ":") for h in headings
            ):
                break
            if line:
                captured.append(line.lstrip("•-* "))
    return captured[:12]


def normalize_skill_list(
    raw_skills: list[str],
    default_category: str = "Technical Skills",
    evidence_map: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Deduplicate and normalize a list of raw skill strings into canonical skill dicts."""
    deduped: dict[str, dict[str, Any]] = {}
    for raw in raw_skills:
        canon, inferred_cat = normalize_skill_name(raw)
        if not canon:
            continue
        key = canon.lower()
        if key not in deduped:
            ev_entry = (evidence_map or {}).get(canon)
            deduped[key] = {
                "name": canon,
                "category": inferred_cat if inferred_cat != "Technical Skills" else default_category,
                "evidence": (ev_entry or {}).get("evidence", "Listed in resume"),
            }
    return list(deduped.values())


async def extract_resume_profile(raw_text: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Combine deterministic skill/section parsing with Groq structured extraction."""
    evidence_map = extract_skills_with_evidence(raw_text)

    # Heuristic baseline sections
    profile: dict[str, Any] = {
        "technicalSkills": [],
        "programmingLanguages": [],
        "frameworksAndLibraries": [],
        "databases": [],
        "developerTools": [],
        "softSkills": [],
        "projects": _extract_section_lines(raw_text, ("projects", "academic projects", "key projects")),
        "workExperience": _extract_section_lines(raw_text, ("experience", "work experience", "employment", "internships")),
        "education": _extract_section_lines(raw_text, ("education", "academic background")),
        "certifications": _extract_section_lines(raw_text, ("certifications", "certificates", "licenses")),
    }

    if is_groq_configured():
        try:
            llm_extracted = await invoke_structured_chain(
                RESUME_EXTRACTION_PROMPT,
                {"resume_text": raw_text[:20000]},
                StructuredResumeExtraction,
                temperature=0.1,
            )
            for field in (
                "projects",
                "workExperience",
                "education",
                "certifications",
            ):
                vals = [v.strip() for v in getattr(llm_extracted, field) if v.strip()]
                if vals:
                    profile[field] = vals

            llm_skill_buckets = [
                ("programmingLanguages", llm_extracted.programmingLanguages),
                ("frameworksAndLibraries", llm_extracted.frameworksAndLibraries),
                ("databases", llm_extracted.databases),
                ("developerTools", llm_extracted.developerTools),
                ("softSkills", llm_extracted.softSkills),
                ("technicalSkills", llm_extracted.technicalSkills),
            ]
            for bucket_name, items in llm_skill_buckets:
                for item in items:
                    canon, _ = normalize_skill_name(item)
                    if canon and canon not in evidence_map:
                        evidence_map[canon] = {
                            "name": canon,
                            "category": bucket_name,
                            "evidence": f"Extracted from resume ({item})",
                        }
        except Exception as exc:
            logger.warning("[ResumeService] Groq extraction fallback to deterministic parser: %s", exc)

    # Group normalized skills cleanly into profile categories
    cat_to_profile_key = {
        "Programming Languages": "programmingLanguages",
        "Frameworks & Libraries": "frameworksAndLibraries",
        "Databases": "databases",
        "Developer Tools": "developerTools",
        "Soft Skills": "softSkills",
        "Technical Skills": "technicalSkills",
    }

    normalized_skills: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for skill_name, info in evidence_map.items():
        canon, cat = normalize_skill_name(skill_name)
        if not canon or canon.lower() in seen_names:
            continue
        seen_names.add(canon.lower())
        entry = {
            "name": canon,
            "category": cat,
            "evidence": info.get("evidence", ""),
        }
        normalized_skills.append(entry)
        target_key = cat_to_profile_key.get(cat, "technicalSkills")
        profile[target_key].append(canon)

    return profile, normalized_skills


async def save_and_parse_resume(
    *,
    user_id: str,
    file: UploadFile,
    title: str | None = None,
) -> dict[str, Any]:
    """Validate/save resume PDF, extract text with PyMuPDF, normalize skills, and persist."""
    saved = await validate_and_save_pdf(file)
    try:
        extracted = await asyncio.to_thread(extract_pdf_pages_sync, saved["filePath"])
    except Exception:
        Path(saved["filePath"]).unlink(missing_ok=True)
        raise

    raw_text = extracted["fullText"]
    profile, normalized_skills = await extract_resume_profile(raw_text)
    resolved_title = (title or "").strip() or Path(saved["originalName"]).stem

    doc = await career_repository.create_resume(
        user_id=user_id,
        title=resolved_title,
        original_name=saved["originalName"],
        file_path=saved["filePath"],
        file_size=saved["fileSize"],
        raw_text=raw_text,
        extracted_profile=profile,
        normalized_skills=normalized_skills,
    )
    return doc


async def get_user_resumes(user_id: str) -> list[dict[str, Any]]:
    """List saved resumes for authenticated user."""
    resumes = await career_repository.find_resumes_by_user(user_id)
    return serialize_doc(resumes)


async def get_resume_for_analysis(resume_id: str, user_id: str) -> dict[str, Any]:
    """Fetch a saved resume owned by user for analysis."""
    resume = await career_repository.find_resume_by_id_and_user(resume_id, user_id)
    if not resume:
        raise ApiError(404, "Selected resume not found.")
    return resume


async def delete_user_resume(resume_id: str, user_id: str) -> bool:
    """Delete a saved resume owned by user and remove local file."""
    deleted = await career_repository.delete_resume(resume_id, user_id)
    if not deleted:
        raise ApiError(404, "Resume not found.")
    file_path = deleted.get("filePath")
    if file_path:
        Path(file_path).unlink(missing_ok=True)
    return True
