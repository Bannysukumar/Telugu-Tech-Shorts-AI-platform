from fastapi import APIRouter

from app.api import activity, analytics, auth, categories, dashboard, diagnostics, growth, jobs, scheduler, settings, system, topics, videos, youtube

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(videos.router)
api_router.include_router(jobs.router)
api_router.include_router(topics.router)
api_router.include_router(categories.router)
api_router.include_router(youtube.router)
api_router.include_router(scheduler.router)
api_router.include_router(settings.router)
api_router.include_router(analytics.router)
api_router.include_router(activity.router)
api_router.include_router(system.router)
api_router.include_router(growth.router)
api_router.include_router(diagnostics.router)
