from datetime import datetime
from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
async def overview(start: datetime | None = None, end: datetime | None = None, user=Depends(get_current_user)):
    return await AnalyticsService().overview(start, end)


@router.get("/daily")
async def daily(days: int = 30, user=Depends(get_current_user)):
    return await AnalyticsService().charts(days)


@router.get("/categories")
async def categories(user=Depends(get_current_user)):
    charts = await AnalyticsService().charts(30)
    return {"items": charts["category_distribution"]}


@router.get("/performance")
async def performance(limit: int = 20, refresh: bool = False, user=Depends(get_current_user)):
    return await AnalyticsService().channel_performance(limit=min(max(limit, 1), 50), refresh=refresh)
