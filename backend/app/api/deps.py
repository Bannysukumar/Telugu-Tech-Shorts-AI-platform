from typing import Optional

import jwt
from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AuthError, ForbiddenError
from app.core.security import decode_access_token
from app.repositories.users import UserRepository
from app.utils.ids import parse_object_id

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    authorization: Optional[str] = Header(default=None),
):
    token = None
    if credentials:
        token = credentials.credentials
    elif authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
    if not token:
        token = request.query_params.get("access_token")
    if not token:
        raise AuthError("Authentication required")
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Access token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthError("Invalid access token") from exc
    user = await UserRepository().find_by_id(parse_object_id(payload["sub"], "user"))
    if not user or not user.get("is_active", True):
        raise AuthError("User is not active")
    return user


async def require_admin(user=Depends(get_current_user)):
    if user.get("role") != "admin":
        raise ForbiddenError("Admin role required")
    return user
