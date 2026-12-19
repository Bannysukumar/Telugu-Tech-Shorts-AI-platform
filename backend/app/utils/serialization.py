from datetime import datetime
from typing import Any

from bson import ObjectId

from app.utils.time import isoformat_utc


def serialize_document(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    result: dict[str, Any] = {}
    for key, value in doc.items():
        out_key = "id" if key == "_id" else key
        result[out_key] = serialize_value(value)
    return result


def serialize_value(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return isoformat_utc(value)
    if isinstance(value, list):
        return [serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {("id" if k == "_id" else k): serialize_value(v) for k, v in value.items()}
    return value
