"""AI Career Assistant API routes (`/api/career`)."""

from typing import Any, Optional
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.controllers import career_controller
from app.dependencies.auth import get_current_user
from app.middleware.rate_limiter import limiter

router = APIRouter(tags=["AI Career Assistant"])


@router.post("/analyze")
@limiter.limit("20/minute")
async def analyze_job_vs_resume(
    request: Request,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await career_controller.analyze(request, current_user)


@router.get("/resumes")
async def list_resumes(current_user: dict[str, Any] = Depends(get_current_user)):
    return await career_controller.list_resumes(current_user)


@router.post("/resumes")
async def upload_resume(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await career_controller.upload_resume(current_user, file, title)


@router.delete("/resumes/{resume_id}")
async def delete_resume(
    resume_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await career_controller.delete_resume(current_user, resume_id)


@router.get("/history")
async def get_history(current_user: dict[str, Any] = Depends(get_current_user)):
    return await career_controller.get_history(current_user)


@router.get("/{analysis_id}")
async def get_analysis_by_id(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await career_controller.get_analysis_by_id(current_user, analysis_id)


@router.delete("/{analysis_id}")
async def delete_analysis(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await career_controller.delete_analysis(current_user, analysis_id)
