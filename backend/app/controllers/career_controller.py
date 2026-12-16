"""Controller for AI Career Assistant endpoints (`/api/career`)."""

from typing import Any
from fastapi import Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.schemas.career_schema import CareerAnalyzeJsonRequest
from app.services import career_service, resume_service
from app.utils.api_response import ApiResponse
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc


async def analyze(request: Request, current_user: dict[str, Any]) -> JSONResponse:
    """Analyze a job description against a newly uploaded PDF resume or existing resumeId."""
    content_type = (request.headers.get("content-type") or "").lower()

    if "multipart/form-data" in content_type:
        form = await request.form()
        job_title = str(form.get("jobTitle") or "")
        company_name = str(form.get("companyName") or "")
        job_description = str(form.get("jobDescription") or "")
        resume_id = str(form.get("resumeId") or "").strip() or None
        uploaded = form.get("file")
        file_obj = uploaded if isinstance(uploaded, StarletteUploadFile) else None
    else:
        try:
            raw_body = await request.json()
        except Exception as exc:
            raise ApiError(400, "Invalid request payload.") from exc

        try:
            parsed = CareerAnalyzeJsonRequest.model_validate(raw_body)
        except ValidationError as exc:
            msg = ", ".join(err.get("msg", "Invalid field") for err in exc.errors())
            raise ApiError(400, msg, errors=exc.errors()) from exc

        job_title = parsed.jobTitle
        company_name = parsed.companyName or ""
        job_description = parsed.jobDescription
        resume_id = parsed.resumeId
        file_obj = None

    analysis = await career_service.analyze_job_vs_resume(
        user_id=current_user["id"],
        job_title=job_title,
        company_name=company_name,
        job_description=job_description,
        file=file_obj,
        resume_id=resume_id,
    )
    return ApiResponse.created(analysis, "Career analysis completed successfully.")


async def list_resumes(current_user: dict[str, Any]) -> JSONResponse:
    """List previously uploaded resumes for the authenticated user."""
    resumes = await resume_service.get_user_resumes(current_user["id"])
    return ApiResponse.success(resumes, "Resumes retrieved.")


async def upload_resume(
    current_user: dict[str, Any], file: UploadFile, title: str | None = None
) -> JSONResponse:
    """Upload and parse a PDF resume into the user's career profile."""
    doc = await resume_service.save_and_parse_resume(
        user_id=current_user["id"], file=file, title=title
    )
    doc.pop("rawText", None)
    return ApiResponse.created(serialize_doc(doc), "Resume uploaded and parsed.")


async def delete_resume(current_user: dict[str, Any], resume_id: str) -> JSONResponse:
    """Delete an uploaded resume."""
    await resume_service.delete_user_resume(resume_id, current_user["id"])
    return ApiResponse.success(None, "Resume deleted.")


async def get_history(current_user: dict[str, Any]) -> JSONResponse:
    """Retrieve career analysis history for the authenticated user."""
    history = await career_service.get_career_history(current_user["id"])
    return ApiResponse.success(history, "Career analysis history retrieved.")


async def get_analysis_by_id(
    current_user: dict[str, Any], analysis_id: str
) -> JSONResponse:
    """Retrieve a single career analysis."""
    analysis = await career_service.get_career_analysis_by_id(
        current_user["id"], analysis_id
    )
    return ApiResponse.success(analysis, "Career analysis retrieved.")


async def delete_analysis(
    current_user: dict[str, Any], analysis_id: str
) -> JSONResponse:
    """Delete a career analysis."""
    await career_service.delete_career_analysis(current_user["id"], analysis_id)
    return ApiResponse.success(None, "Career analysis deleted.")
