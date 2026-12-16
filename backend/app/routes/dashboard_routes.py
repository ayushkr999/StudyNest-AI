"""Learning Dashboard API routes (`/api/dashboard`)."""

from typing import Any
from fastapi import APIRouter, Depends

from app.controllers import dashboard_controller
from app.dependencies.auth import get_current_user

router = APIRouter(tags=["Dashboard"])


@router.get("")
@router.get("/", include_in_schema=False)
async def get_dashboard_data(current_user: dict[str, Any] = Depends(get_current_user)):
    return await dashboard_controller.get_dashboard_data(current_user)
