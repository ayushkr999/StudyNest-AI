"""Folder API routes (`/api/folders`)."""

from typing import Any
from fastapi import APIRouter, Depends

from app.controllers import folder_controller
from app.dependencies.auth import get_current_user
from app.schemas.folder_schema import CreateFolderRequest, UpdateFolderRequest

router = APIRouter(tags=["Folders"])


@router.post("")
@router.post("/", include_in_schema=False)
async def create_folder(
    payload: CreateFolderRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await folder_controller.create_folder(current_user, payload)


@router.get("")
@router.get("/", include_in_schema=False)
async def get_folders(current_user: dict[str, Any] = Depends(get_current_user)):
    return await folder_controller.get_folders(current_user)


@router.put("/{folder_id}")
async def update_folder(
    folder_id: str,
    payload: UpdateFolderRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await folder_controller.update_folder(current_user, folder_id, payload)


@router.delete("/{folder_id}")
async def delete_folder(
    folder_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await folder_controller.delete_folder(current_user, folder_id)
