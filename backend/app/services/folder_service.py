"""Business logic service for Folders."""

from typing import Any

from app.repositories.folder_repository import folder_repository
from app.repositories.note_repository import note_repository
from app.schemas.folder_schema import CreateFolderRequest, UpdateFolderRequest
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc


async def create_folder(user_id: str, payload: CreateFolderRequest) -> dict[str, Any]:
    """Create a new study folder for the authenticated user."""
    if payload.parentFolder:
        parent = await folder_repository.find_by_id_and_user(payload.parentFolder, user_id)
        if not parent:
            raise ApiError(404, "Parent folder not found.")

    folder = await folder_repository.create_folder(
        user_id=user_id,
        name=payload.name,
        color=payload.color or "#10b981",
        icon=payload.icon or "folder",
        parent_folder=payload.parentFolder,
    )
    return serialize_doc(folder)


async def get_folders(user_id: str) -> list[dict[str, Any]]:
    """Return user's folders with aggregated `noteCount` per folder."""
    folders = await folder_repository.find_by_user(user_id)
    counts = await note_repository.count_by_folder(user_id)

    results = []
    for folder in folders:
        serialized = serialize_doc(folder)
        serialized["noteCount"] = counts.get(serialized["_id"], 0)
        results.append(serialized)
    return results


async def update_folder(
    user_id: str,
    folder_id: str,
    payload: UpdateFolderRequest,
) -> dict[str, Any]:
    """Update a folder owned by user."""
    updates: dict[str, Any] = {}
    if payload.name is not None and payload.name.strip():
        updates["name"] = payload.name.strip()
    if payload.color is not None:
        updates["color"] = payload.color
    if payload.icon is not None:
        updates["icon"] = payload.icon

    if not updates:
        existing = await folder_repository.find_by_id_and_user(folder_id, user_id)
        if not existing:
            raise ApiError(404, "Folder not found.")
        return serialize_doc(existing)

    updated = await folder_repository.update_folder(folder_id, user_id, updates)
    if not updated:
        raise ApiError(404, "Folder not found.")
    return serialize_doc(updated)


async def delete_folder(user_id: str, folder_id: str) -> bool:
    """Detach all notes in the folder and delete the folder."""
    existing = await folder_repository.find_by_id_and_user(folder_id, user_id)
    if not existing:
        raise ApiError(404, "Folder not found.")

    await note_repository.detach_folder(folder_id, user_id)
    await folder_repository.delete_folder(folder_id, user_id)
    return True
