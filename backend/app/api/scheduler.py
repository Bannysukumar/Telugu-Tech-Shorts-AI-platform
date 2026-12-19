from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.settings import SchedulerUpdateRequest
from app.scheduler.service import SchedulerService
from app.services.activity import log_activity

router = APIRouter(prefix="/scheduler", tags=["scheduler"])


@router.get("")
async def get_scheduler(user=Depends(get_current_user)):
    return await SchedulerService().get_state()


@router.put("")
async def update_scheduler(payload: SchedulerUpdateRequest, user=Depends(get_current_user)):
    result = await SchedulerService().update_state(payload)
    await log_activity("schedule_changed", "Scheduler settings updated", user_id=user["_id"], entity_type="scheduler")
    return result


@router.post("/pause")
async def pause_scheduler(user=Depends(get_current_user)):
    result = await SchedulerService().pause()
    await log_activity("schedule_changed", "Scheduler paused", user_id=user["_id"], entity_type="scheduler")
    return result


@router.post("/resume")
async def resume_scheduler(user=Depends(get_current_user)):
    result = await SchedulerService().resume()
    await log_activity("schedule_changed", "Scheduler resumed", user_id=user["_id"], entity_type="scheduler")
    return result


@router.get("/history")
async def scheduler_history(user=Depends(get_current_user)):
    return {"items": await SchedulerService().history()}
