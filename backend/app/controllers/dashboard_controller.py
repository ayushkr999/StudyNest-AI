"""Controller for Learning Dashboard endpoint."""

from typing import Any
from fastapi.responses import JSONResponse

from app.services import dashboard_service
from app.utils.api_response import ApiResponse


async def get_dashboard_data(current_user: dict[str, Any]) -> JSONResponse:
    """Return aggregated dashboard metrics and recent learning activity."""
    data = await dashboard_service.get_dashboard_analytics(current_user["id"])
    return ApiResponse.success(data, "Dashboard analytics retrieved.")
