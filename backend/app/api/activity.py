from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.repositories.activity import ActivityRepository
from app.utils.serialization import serialize_document

router = APIRouter(prefix="/activity-logs", tags=["activity"])


@router.get("")
async def list_activity(page: int = 1, page_size: int = 30, action: str | None = None, user=Depends(get_current_user)):
    query = {"action": action} if action else {}
    items, total = await ActivityRepository().list_logs(query, (page - 1) * page_size, page_size)
    return {
        "items": [serialize_document(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
    }
