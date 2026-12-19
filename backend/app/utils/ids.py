from bson import ObjectId
from bson.errors import InvalidId

from app.core.exceptions import AppError


def parse_object_id(value: str, field_name: str = "id") -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise AppError(f"Invalid {field_name}", status_code=422, code="invalid_id") from exc


def serialize_id(value: ObjectId | str | None) -> str | None:
    if value is None:
        return None
    return str(value)
