import asyncio
import os
import signal
import time
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.logging import configure_logging
from app.database.indexes import ensure_indexes
from app.database.mongo import close_mongo, connect_mongo
from app.scheduler.service import SchedulerService
from app.services.seed import seed_defaults
from app.utils.files import storage_root

HEARTBEAT = Path("/tmp/scheduler.heartbeat") if os.name != "nt" else Path(os.environ.get("TEMP", ".")) / "tts-scheduler.heartbeat"
shutdown_event = asyncio.Event()


def _handle_stop(*_args) -> None:
    shutdown_event.set()


async def tick_job() -> None:
    HEARTBEAT.write_text(str(time.time()), encoding="utf-8")
    service = SchedulerService()
    await service.tick()


async def main() -> None:
    configure_logging()
    storage_root()
    db = await connect_mongo()
    await ensure_indexes(db)
    await seed_defaults()
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(tick_job, "interval", minutes=1, id="daily-slots", replace_existing=True, max_instances=1)
    scheduler.start()
    await tick_job()
    await shutdown_event.wait()
    scheduler.shutdown(wait=False)
    await close_mongo()


if __name__ == "__main__":
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)
    asyncio.run(main())
