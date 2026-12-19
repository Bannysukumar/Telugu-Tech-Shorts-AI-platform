from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.topic import CategoryCreateRequest, CategoryUpdateRequest
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("")
async def list_categories(user=Depends(get_current_user)):
    return {"items": await CategoryService().list_categories()}


@router.post("")
async def create_category(payload: CategoryCreateRequest, user=Depends(get_current_user)):
    return await CategoryService().create(payload)


@router.put("/{category_id}")
async def update_category(category_id: str, payload: CategoryUpdateRequest, user=Depends(get_current_user)):
    return await CategoryService().update(category_id, payload)


@router.delete("/{category_id}")
async def delete_category(category_id: str, user=Depends(get_current_user)):
    await CategoryService().delete(category_id)
    return {"message": "Category deleted"}
