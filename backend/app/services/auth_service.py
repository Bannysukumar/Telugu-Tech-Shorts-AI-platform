from datetime import timedelta, timezone
from typing import Any, Optional

from bson import ObjectId
from fastapi import Request, Response

from app.core.config import get_settings
from app.core.exceptions import AuthError, ForbiddenError, RateLimitError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    generate_csrf_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    utcnow,
    verify_password,
)
from app.database.mongo import get_database
from app.repositories.users import UserRepository
from app.services.activity import log_activity


REFRESH_COOKIE = "tts_refresh_token"
CSRF_COOKIE = "tts_csrf_token"


class AuthService:
    def __init__(self):
        self.users = UserRepository()
        self.db = get_database()
        self.settings = get_settings()

    async def _attempt_key(self, email: str, ip: str) -> str:
        return f"{email.lower().strip()}|{ip}"

    def _as_aware(self, value):
        if value is None:
            return None
        if getattr(value, "tzinfo", None) is None:
            return value.replace(tzinfo=timezone.utc)
        return value

    async def _check_lockout(self, email: str, ip: str) -> None:
        key = await self._attempt_key(email, ip)
        record = await self.db.login_attempts.find_one({"key": key})
        if not record:
            return
        locked_until = self._as_aware(record.get("locked_until"))
        now = utcnow()
        if locked_until and locked_until > now:
            raise RateLimitError("Account temporarily locked due to failed login attempts")
        # Expired or incomplete lock records should not keep blocking forever.
        if record.get("count", 0) >= self.settings.login_rate_limit:
            await self.db.login_attempts.delete_one({"key": key})
            return

    async def _record_failure(self, email: str, ip: str) -> None:
        key = await self._attempt_key(email, ip)
        now = utcnow()
        record = await self.db.login_attempts.find_one({"key": key})
        count = (record.get("count", 0) if record else 0) + 1
        locked_until = None
        if count >= self.settings.login_rate_limit:
            locked_until = now + timedelta(minutes=self.settings.login_lockout_minutes)
        await self.db.login_attempts.update_one(
            {"key": key},
            {
                "$set": {
                    "key": key,
                    "count": count,
                    "locked_until": locked_until,
                    "expires_at": now + timedelta(minutes=self.settings.login_lockout_minutes * 2),
                    "updated_at": now,
                }
            },
            upsert=True,
        )

    async def _clear_failures(self, email: str, ip: str) -> None:
        await self.db.login_attempts.delete_one({"key": await self._attempt_key(email, ip)})

    def _set_auth_cookies(self, response: Response, refresh_token: str, csrf_token: str, remember: bool) -> None:
        max_age = (
            self.settings.refresh_token_remember_days if remember else self.settings.refresh_token_expire_days
        ) * 86400
        response.set_cookie(
            REFRESH_COOKIE,
            refresh_token,
            httponly=True,
            secure=self.settings.cookie_secure,
            samesite=self.settings.cookie_samesite,
            max_age=max_age,
            path="/api/v1/auth",
        )
        response.set_cookie(
            CSRF_COOKIE,
            csrf_token,
            httponly=False,
            secure=self.settings.cookie_secure,
            samesite=self.settings.cookie_samesite,
            max_age=max_age,
            path="/",
        )

    def clear_auth_cookies(self, response: Response) -> None:
        response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")
        response.delete_cookie(CSRF_COOKIE, path="/")

    def public_user(self, user: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": str(user["_id"]),
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "is_active": user.get("is_active", True),
        }

    async def login(self, email: str, password: str, remember: bool, request: Request, response: Response) -> dict:
        ip = request.client.host if request.client else "unknown"
        await self._check_lockout(email, ip)
        user = await self.users.find_by_email(email)
        if not user or not verify_password(password, user["password_hash"]):
            await self._record_failure(email, ip)
            raise AuthError("Invalid email or password")
        if not user.get("is_active", True):
            raise ForbiddenError("Account is disabled")
        if user.get("role") not in {"admin", "editor"}:
            raise ForbiddenError("Insufficient role")

        await self._clear_failures(email, ip)
        if password_needs_rehash(user["password_hash"]):
            await self.users.update_by_id(user["_id"], {"password_hash": hash_password(password), "updated_at": utcnow()})

        access = create_access_token(str(user["_id"]), extra={"role": user["role"], "email": user["email"]})
        refresh, expires = create_refresh_token(str(user["_id"]), remember=remember)
        csrf = generate_csrf_token()
        await self.db.refresh_tokens.insert_one(
            {
                "user_id": user["_id"],
                "token_hash": hash_token(refresh),
                "expires_at": expires,
                "revoked": False,
                "remember": remember,
                "created_at": utcnow(),
                "user_agent": request.headers.get("user-agent"),
                "ip": ip,
            }
        )
        await self.users.update_by_id(user["_id"], {"last_login": utcnow(), "updated_at": utcnow()})
        await log_activity("login", f"User {user['email']} logged in", user_id=user["_id"], entity_type="user", entity_id=str(user["_id"]))
        self._set_auth_cookies(response, refresh, csrf, remember)
        return {
            "access_token": access,
            "token_type": "bearer",
            "expires_in": self.settings.access_token_expire_minutes * 60,
            "csrf_token": csrf,
            "user": self.public_user(user),
        }

    async def refresh(self, request: Request, response: Response, csrf_header: Optional[str]) -> dict:
        refresh_token = request.cookies.get(REFRESH_COOKIE)
        csrf_cookie = request.cookies.get(CSRF_COOKIE)
        if not refresh_token:
            raise AuthError("Refresh token missing")
        if not csrf_header or not csrf_cookie or csrf_header != csrf_cookie:
            raise AuthError("CSRF validation failed")
        try:
            payload = decode_refresh_token(refresh_token)
        except Exception as exc:
            raise AuthError("Invalid refresh token") from exc

        stored = await self.db.refresh_tokens.find_one({"token_hash": hash_token(refresh_token), "revoked": False})
        if not stored:
            raise AuthError("Refresh token reuse detected or token revoked")

        await self.db.refresh_tokens.update_one({"_id": stored["_id"]}, {"$set": {"revoked": True, "revoked_at": utcnow()}})
        user = await self.users.find_by_id(ObjectId(payload["sub"]))
        if not user or not user.get("is_active", True):
            raise AuthError("User is not active")

        remember = bool(payload.get("remember"))
        access = create_access_token(str(user["_id"]), extra={"role": user["role"], "email": user["email"]})
        new_refresh, expires = create_refresh_token(str(user["_id"]), remember=remember)
        csrf = generate_csrf_token()
        await self.db.refresh_tokens.insert_one(
            {
                "user_id": user["_id"],
                "token_hash": hash_token(new_refresh),
                "expires_at": expires,
                "revoked": False,
                "remember": remember,
                "created_at": utcnow(),
            }
        )
        self._set_auth_cookies(response, new_refresh, csrf, remember)
        return {
            "access_token": access,
            "token_type": "bearer",
            "expires_in": self.settings.access_token_expire_minutes * 60,
            "csrf_token": csrf,
            "user": self.public_user(user),
        }

    async def logout(self, request: Request, response: Response, user_id: Optional[str] = None) -> None:
        refresh_token = request.cookies.get(REFRESH_COOKIE)
        if refresh_token:
            await self.db.refresh_tokens.update_one(
                {"token_hash": hash_token(refresh_token)},
                {"$set": {"revoked": True, "revoked_at": utcnow()}},
            )
        self.clear_auth_cookies(response)
        if user_id:
            await log_activity("logout", "User logged out", user_id=user_id, entity_type="user", entity_id=user_id)
