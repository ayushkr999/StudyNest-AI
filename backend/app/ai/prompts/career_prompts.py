"""LangChain prompt templates for AI Career Assistant (Resume/JD extraction & suggestions)."""

from langchain_core.prompts import ChatPromptTemplate

RESUME_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an accurate ATS resume parser. Extract ONLY facts explicitly stated in the resume text. Never invent or infer unstated skills, jobs, projects, or degrees.",
        ),
        (
            "human",
            """Extract structured information from the following resume text into the requested JSON schema:
- technicalSkills
- programmingLanguages
- frameworksAndLibraries
- databases
- developerTools
- softSkills
- projects (brief verified titles/descriptions from resume)
- workExperience (verified roles/companies/durations from resume)
- education (verified degrees/institutions from resume)
- certifications (verified certifications from resume)

Resume Text:
{resume_text}""",
        ),
    ]
)

JOB_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a technical recruiter parsing a job description into structured requirements.",
        ),
        (
            "human",
            """Parse the following job description for "{job_title}"{company_clause} into:
- mandatorySkills (required technical & core skills)
- preferredSkills (nice-to-have / bonus / preferred skills)
- keywords (important domain, architecture, methodology, and role keywords)
- experienceRequirements (years or specific experience expectations)
- educationRequirements (degree or certification expectations)

Job Description:
{job_description}""",
        ),
    ]
)

CAREER_IMPROVEMENT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are an ethical, senior technical career coach.
CRITICAL RULES:
1. NEVER fabricate experience, qualifications, certifications, metrics, or projects that are not in the verified resume.
2. When suggesting bullet-point or summary improvements, frame them strictly as ways to better articulate the candidate's VERIFIED projects/experience or highlight placeholders where the candidate can add their own real metrics.
3. Clearly distinguish verified resume facts from actionable recommendations.""",
        ),
        (
            "human",
            """Target Role: {job_title}{company_clause}
Overall Deterministic Match Score: {overall_score}%

Verified Resume Profile:
- Projects: {verified_projects}
- Work Experience: {verified_experience}
- Education: {verified_education}
- Certifications: {verified_certifications}

Matched Skills: {matched_skills}
Missing Mandatory Skills: {missing_mandatory}
Missing Preferred Skills: {missing_preferred}
Partially Matched Skills: {partial_skills}
Missing Keywords: {missing_keywords}

Resume Excerpt:
{resume_excerpt}

Provide actionable, honest improvement suggestions matching the structured schema.""",
        ),
    ]
)
