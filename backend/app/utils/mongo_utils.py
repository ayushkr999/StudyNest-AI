"""MongoDB ObjectId and document serialization utilities."""

from datetime import datetime
from typing import Any
from bson import ObjectId
from bson.errors import InvalidId

from app.utils.exceptions import ApiError


def to_object_id(value: str | ObjectId, label: str = "resource identifier") -> ObjectId:
    """Validate and convert a string into a BSON ObjectId."""
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError) as exc:
        raise ApiError(400, f"Invalid {label}: {value}") from exc


def serialize_doc(doc: Any) -> Any:
    """Recursively convert MongoDB documents (ObjectId, datetime) into JSON-safe dicts."""
    if doc is None:
        return None
    if isinstance(doc, ObjectId):
        return str(doc)
    if isinstance(doc, datetime):
        return doc.isoformat()
    if isinstance(doc, list):
        return [serialize_doc(item) for item in doc]
    if isinstance(doc, dict):
        return {key: serialize_doc(val) for key, val in doc.items()}
    return doc
