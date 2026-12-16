"""Controller for Folder endpoints."""

from typing import Any
from fastapi.responses import JSONResponse

from app.schemas.folder_schema import CreateFolderRequest, UpdateFolderRequest
from app.services import folder_service
from app.utils.api_response import ApiResponse


async def create_folder(
    current_user: dict[str, Any],
    payload: CreateFolderRequest,
) -> JSONResponse:
    """Create a new study folder."""
    folder = await folder_service.create_folder(current_user["id"], payload)
    return ApiResponse.created(folder, "Folder created successfully.")


async def get_folders(current_user: dict[str, Any]) -> JSONResponse:
    """List folders owned by authenticated user."""
    folders = await folder_service.get_folders(current_user["id"])
    return ApiResponse.success(folders, "Folders retrieved.")


async def update_folder(
    current_user: dict[str, Any],
    folder_id: str,
    payload: UpdateFolderRequest,
) -> JSONResponse:
    """Update a study folder."""
    folder = await folder_service.update_folder(current_user["id"], folder_id, payload)
    return ApiResponse.success(folder, "Folder updated successfully.")


async def delete_folder(
    current_user: dict[str, Any],
    folder_id: str,
) -> JSONResponse:
    """Delete a study folder and detach its notes."""
    await folder_service.delete_folder(current_user["id"], folder_id)
    return ApiResponse.success(None, "Folder deleted successfully.")
