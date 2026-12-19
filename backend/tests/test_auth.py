import pytest


@pytest.mark.asyncio
async def test_login_success(app_client):
    response = await app_client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "SuperSecret123"})
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["user"]["email"] == "admin@example.com"


@pytest.mark.asyncio
async def test_login_failure(app_client):
    response = await app_client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "wrong-password"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_requires_auth(app_client):
    response = await app_client.get("/api/v1/dashboard/stats")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_and_refresh_and_logout(auth_client):
    me = await auth_client.get("/api/v1/auth/me")
    assert me.status_code == 200
    refresh = await auth_client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 200
    logout = await auth_client.post("/api/v1/auth/logout")
    assert logout.status_code == 200
