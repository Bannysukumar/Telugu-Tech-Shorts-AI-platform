import asyncio
import os
import signal
import socket
import time
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.indexes import ensure_indexes
from app.database.mongo import close_mongo, connect_mongo
from app.services.activity import log_activity
from app.services.job_service import JobService
from app.services.seed import seed_defaults
from app.utils.files import storage_root
from app.utils.time import utcnow
from app.workers.pipeline import GenerationPipeline

HEARTBEAT = Path("/tmp/worker.heartbeat") if os.name != "nt" else Path(os.environ.get("TEMP", ".")) / "tts-worker.heartbeat"
shutdown_event = asyncio.Event()


def _handle_stop(*_args) -> None:
    shutdown_event.set()


async def update_worker_status(db, worker_id: str, status: str, job_id=None) -> None:
    await db.worker_status.update_one(
        {"worker_id": worker_id},
        {
            "$set": {
                "worker_id": worker_id,
                "status": status,
                "current_job_id": str(job_id) if job_id else None,
                "hostname": socket.gethostname(),
                "heartbeat_at": utcnow(),
            }
        },
        upsert=True,
    )


async def process_once(worker_id: str) -> bool:
    settings = get_settings()
    jobs = JobService()
    db = jobs.jobs.db
    job = await jobs.jobs.claim_next(worker_id, settings.job_timeout_seconds)
    HEARTBEAT.write_text(str(time.time()), encoding="utf-8")
    if not job:
        await update_worker_status(db, worker_id, "idle")
        return False

    await update_worker_status(db, worker_id, "busy", job["_id"])
    pipeline = GenerationPipeline(jobs)

    async def _keep_alive() -> None:
        while True:
            HEARTBEAT.write_text(str(time.time()), encoding="utf-8")
            await jobs.jobs.heartbeat(job["_id"])
            await update_worker_status(db, worker_id, "busy", job["_id"])
            await asyncio.sleep(10)

    heartbeat_task = asyncio.create_task(_keep_alive())
    try:
        await asyncio.wait_for(pipeline.run(job), timeout=settings.job_timeout_seconds)
        await jobs.jobs.update_by_id(
            job["_id"],
            {
                "status": "completed",
                "progress": 100,
                "completed_at": utcnow(),
                "updated_at": utcnow(),
                "error_message": None,
            },
        )
        await db.videos.update_one(
            {"_id": job["video_id"]},
            {"$set": {"auto_retry": None, "error_message": None, "updated_at": utcnow()}},
        )
    except Exception as exc:
        from app.workers.auto_heal import apply_auto_heal

        attempts = job.get("attempts", 1)
        max_attempts = job.get("max_attempts", settings.job_max_attempts)
        message = str(exc)
        await jobs.append_log(job["_id"], f"Error: {message}")
        heal = await apply_auto_heal(db, job["video_id"], message, attempts, max_attempts)
        classification = heal["classification"]
        if heal["heal_actions"]:
            await jobs.append_log(job["_id"], f"Auto-heal: {', '.join(heal['heal_actions'])}")

        if classification.get("retryable") and attempts < max_attempts:
            delay = min(300, 2 ** attempts)
            await jobs.jobs.update_by_id(
                job["_id"],
                {
                    "status": "queued",
                    "error_message": message,
                    "current_stage": "FAILED",
                    "updated_at": utcnow(),
                    "retry_after": utcnow(),
                },
            )
            await db.videos.update_one(
                {"_id": job["video_id"]},
                {
                    "$set": {
                        "auto_retry.next_retry_at": utcnow(),
                        "auto_retry.status": "retrying",
                        "updated_at": utcnow(),
                    },
                    "$inc": {"retry_count": 1},
                },
            )
            await jobs.append_log(job["_id"], f"Auto-retry scheduled in {delay}s (attempt {attempts}/{max_attempts})")
            await asyncio.sleep(delay)
        else:
            await jobs.jobs.update_by_id(
                job["_id"],
                {
                    "status": "failed",
                    "current_stage": "FAILED",
                    "error_message": message,
                    "completed_at": utcnow(),
                    "updated_at": utcnow(),
                },
            )
            await db.videos.update_one(
                {"_id": job["video_id"]},
                {
                    "$set": {
                        "generation_status": "failed" if job["job_type"] != "upload_video" else "completed",
                        "publishing_status": "failed" if job["job_type"] in {"upload_video", "retry_upload"} else "draft",
                        "error_message": message,
                        "auto_retry.status": "exhausted" if classification.get("retryable") else "needs_manual_fix",
                        "updated_at": utcnow(),
                    },
                    "$inc": {"retry_count": 1},
                },
            )
            await log_activity(
                "upload_failed" if "upload" in job["job_type"] else "video_failed",
                message,
                entity_type="video",
                entity_id=str(job["video_id"]),
                status="failed",
            )
    finally:
        heartbeat_task.cancel()
    await update_worker_status(db, worker_id, "idle")
    return True


async def main() -> None:
    configure_logging()
    storage_root()
    db = await connect_mongo()
    await ensure_indexes(db)
    await seed_defaults()
    worker_id = f"worker-{socket.gethostname()}-{os.getpid()}"
    settings = get_settings()
    concurrency = max(1, int(settings.worker_concurrency))

    async def loop() -> None:
        while not shutdown_event.is_set():
            HEARTBEAT.write_text(str(time.time()), encoding="utf-8")
            did_work = await process_once(worker_id)
            if not did_work:
                try:
                    await asyncio.wait_for(shutdown_event.wait(), timeout=2)
                except asyncio.TimeoutError:
                    pass

    tasks = [asyncio.create_task(loop()) for _ in range(concurrency)]
    await shutdown_event.wait()
    for task in tasks:
        task.cancel()
    await close_mongo()


if __name__ == "__main__":
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)
    asyncio.run(main())
