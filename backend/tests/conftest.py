import os
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

TEST_DB = "telugu_tech_shorts_test"
MONGO_URI = os.environ.get("TEST_MONGODB_URI", "mongodb://127.0.0.1:27018")

os.environ["APP_ENV"] = "development"
os.environ["MONGODB_URI"] = MONGO_URI
os.environ["MONGO_DATABASE"] = TEST_DB
os.environ["STORAGE_ROOT"] = str(Path(__file__).resolve().parent / ".tmp" / "storage")
os.environ["JWT_SECRET_KEY"] = "test-access-secret-key-32-bytes-min"
os.environ["JWT_REFRESH_SECRET_KEY"] = "test-refresh-secret-key-32-bytes-min"
os.environ["CSRF_SECRET"] = "test-csrf-secret"
os.environ["CONFIG_DIR"] = str(Path(__file__).resolve().parents[2] / "config")
os.environ["CORS_ORIGINS"] = "http://test"
os.environ["OLLAMA_BASE_URL"] = "http://127.0.0.1:11434"

from app.core.config import get_settings

get_settings.cache_clear()


@pytest.fixture
async def app_client():
    from app.database.mongo import close_mongo, connect_mongo, get_database
    from app.database.indexes import ensure_indexes
    from app.main import create_app
    from app.services.seed import seed_defaults
    from app.core.security import hash_password
    from app.utils.time import utcnow

    await close_mongo()
    db = await connect_mongo()
    for name in await db.list_collection_names():
        await db.drop_collection(name)
    await ensure_indexes(db)
    await seed_defaults()
    await db.users.insert_one(
        {
            "name": "Test Admin",
            "email": "admin@example.com",
            "password_hash": hash_password("SuperSecret123"),
            "role": "admin",
            "is_active": True,
            "last_login": None,
            "created_at": utcnow(),
            "updated_at": utcnow(),
        }
    )
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    await close_mongo()


@pytest.fixture
async def auth_client(app_client):
    response = await app_client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "SuperSecret123", "remember_me": False})
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    app_client.headers["Authorization"] = f"Bearer {token}"
    app_client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return app_client
