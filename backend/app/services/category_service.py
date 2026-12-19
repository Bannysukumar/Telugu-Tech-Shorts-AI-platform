from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.categories import CategoryRepository
from app.utils.ids import parse_object_id
from app.utils.serialization import serialize_document
from app.utils.time import utcnow


class CategoryService:
    def __init__(self):
        self.repo = CategoryRepository()

    async def list_categories(self):
        items = await self.repo.list_all()
        return [serialize_document(item) for item in items]

    async def create(self, payload):
        if await self.repo.find_by_name(payload.name):
            raise ConflictError("Category already exists")
        saved = await self.repo.insert(
            {
                "name": payload.name.strip(),
                "description": payload.description,
                "enabled": payload.enabled,
                "priority": payload.priority,
                "created_at": utcnow(),
            }
        )
        return serialize_document(saved)

    async def update(self, category_id: str, payload):
        oid = parse_object_id(category_id)
        existing = await self.repo.find_by_id(oid)
        if not existing:
            raise NotFoundError("Category not found")
        updates = payload.model_dump(exclude_unset=True)
        if "name" in updates and updates["name"]:
            other = await self.repo.find_by_name(updates["name"])
            if other and other["_id"] != oid:
                raise ConflictError("Category already exists")
        saved = await self.repo.update_by_id(oid, updates)
        return serialize_document(saved)

    async def delete(self, category_id: str):
        oid = parse_object_id(category_id)
        deleted = await self.repo.delete_by_id(oid)
        if not deleted:
            raise NotFoundError("Category not found")
