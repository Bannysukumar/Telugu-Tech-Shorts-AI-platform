from fastapi import APIRouter, Depends, Query

from app.api.deps import require_admin
from app.growth.service import GrowthService
from app.schemas.growth import CategoryEnableRequest, DiscoveryReviewRequest, GrowthControlsUpdate

router = APIRouter(prefix="/growth", tags=["growth"])


@router.get("/overview")
async def growth_overview(_user=Depends(require_admin)):
    return await GrowthService().overview()


@router.get("/topics")
async def growth_topics(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    _user=Depends(require_admin),
):
    return await GrowthService().list_discoveries(page=page, page_size=page_size, status=status)


@router.post("/topics/discover")
async def run_discovery(_user=Depends(require_admin)):
    return await GrowthService().run_discovery()


@router.post("/topics/{discovery_id}/review")
async def review_discovery(discovery_id: str, payload: DiscoveryReviewRequest, _user=Depends(require_admin)):
    return await GrowthService().review_discovery(discovery_id, payload.approve)


@router.get("/categories")
async def growth_categories(_user=Depends(require_admin)):
    return await GrowthService().category_intelligence()


@router.post("/categories/{category_id}/enable")
async def enable_category(category_id: str, payload: CategoryEnableRequest, _user=Depends(require_admin)):
    return await GrowthService().set_category_enabled(category_id, payload.enabled)


@router.get("/content")
async def content_optimizer(_user=Depends(require_admin)):
    return await GrowthService().content_optimizer()


@router.get("/publishing")
async def publishing_optimizer(_user=Depends(require_admin)):
    return await GrowthService().publishing_optimizer()


@router.get("/learning")
async def learning_center(_user=Depends(require_admin)):
    return await GrowthService().learning_center()


@router.post("/learning/collect")
async def collect_learning(_user=Depends(require_admin)):
    return await GrowthService().run_learning()


@router.get("/controls")
async def get_controls(_user=Depends(require_admin)):
    return await GrowthService().get_controls()


@router.put("/controls")
async def update_controls(payload: GrowthControlsUpdate, _user=Depends(require_admin)):
    return await GrowthService().update_controls(payload.model_dump(exclude_unset=True))
