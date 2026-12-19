from typing import Any, Optional

from bson import ObjectId

from app.database.mongo import get_database
from app.utils.time import utcnow


async def log_activity(
    action: str,
    description: str,
    *,
    user_id: Optional[ObjectId | str] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    status: str = "success",
    extra: Optional[dict[str, Any]] = None,
) -> None:
    db = get_database()
    doc = {
        "user_id": ObjectId(user_id) if isinstance(user_id, str) and ObjectId.is_valid(user_id) else user_id,
        "action": action,
        "description": description,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "status": status,
        "extra": extra or {},
        "created_at": utcnow(),
    }
    await db.activity_logs.insert_one(doc)
