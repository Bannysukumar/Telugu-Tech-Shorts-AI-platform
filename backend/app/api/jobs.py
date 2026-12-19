import asyncio
import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.api.deps import get_current_user
from app.services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
async def list_jobs(page: int = 1, page_size: int = 20, status: str | None = None, user=Depends(get_current_user)):
    return await JobService().list_jobs(page, page_size, status)


@router.get("/{job_id}")
async def get_job(job_id: str, user=Depends(get_current_user)):
    return await JobService().get(job_id)


@router.get("/{job_id}/progress")
async def job_progress(job_id: str, request: Request, user=Depends(get_current_user)):
    service = JobService()

    async def event_stream():
        last = None
        while True:
            if await request.is_disconnected():
                break
            job = await service.get(job_id)
            payload = json.dumps(job)
            if payload != last:
                yield f"data: {payload}\n\n"
                last = payload
            if job.get("status") in {"completed", "failed"}:
                break
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
