from fastapi import APIRouter, Depends, Header, Request, Response

from app.api.deps import get_current_user
from app.schemas.auth import LoginRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(payload: LoginRequest, request: Request, response: Response):
    return await AuthService().login(payload.email, payload.password, payload.remember_me, request, response)


@router.post("/refresh")
async def refresh(request: Request, response: Response, x_csrf_token: str | None = Header(default=None)):
    return await AuthService().refresh(request, response, x_csrf_token)


@router.post("/logout")
async def logout(request: Request, response: Response, user=Depends(get_current_user)):
    await AuthService().logout(request, response, str(user["_id"]))
    return {"message": "Logged out"}


@router.get("/me")
async def me(user=Depends(get_current_user)):
    return AuthService().public_user(user)
