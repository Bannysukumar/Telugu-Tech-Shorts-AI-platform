import json
from datetime import datetime, timezone
from typing import Any, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import decrypt_secret, encrypt_secret
from app.repositories.youtube import YouTubeAccountRepository
from app.utils.time import utcnow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.readonly",
]


class YouTubeServiceClient:
    def __init__(self):
        self.settings = get_settings()
        self._accounts = None

    @property
    def accounts(self) -> YouTubeAccountRepository:
        if self._accounts is None:
            self._accounts = YouTubeAccountRepository()
        return self._accounts

    def _client_config(self) -> dict:
        if not self.settings.youtube_client_id or not self.settings.youtube_client_secret:
            raise AppError("YouTube OAuth client is not configured", status_code=400, code="youtube_not_configured")
        return {
            "web": {
                "client_id": self.settings.youtube_client_id,
                "client_secret": self.settings.youtube_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [self.settings.youtube_redirect_uri],
            }
        }

    def authorization_url(self, state: str) -> tuple[str, str | None]:
        flow = Flow.from_client_config(self._client_config(), scopes=SCOPES, redirect_uri=self.settings.youtube_redirect_uri)
        url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
            state=state,
        )
        return url, getattr(flow, "code_verifier", None)

    async def exchange_code(self, code: str, code_verifier: str | None = None) -> dict[str, Any]:
        flow = Flow.from_client_config(self._client_config(), scopes=SCOPES, redirect_uri=self.settings.youtube_redirect_uri)
        if code_verifier:
            flow.code_verifier = code_verifier
        flow.fetch_token(code=code)
        credentials = flow.credentials
        youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        channels = youtube.channels().list(part="snippet,contentDetails,statistics", mine=True).execute()
        items = channels.get("items") or []
        if not items:
            raise AppError("No YouTube channel found for this Google account", status_code=400, code="youtube_no_channel")
        channel = items[0]
        payload = {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": list(credentials.scopes or SCOPES),
            "expiry": credentials.expiry.isoformat() if credentials.expiry else None,
        }
        existing = await self.accounts.get_any()
        doc = {
            "channel_id": channel["id"],
            "channel_name": channel["snippet"]["title"],
            "channel_statistics": channel.get("statistics", {}),
            "encrypted_oauth_credentials": encrypt_secret(json.dumps(payload)),
            "connected": True,
            "token_expiry": credentials.expiry.replace(tzinfo=timezone.utc) if credentials.expiry else None,
            "updated_at": utcnow(),
        }
        if existing:
            await self.accounts.update_by_id(existing["_id"], doc)
        else:
            doc["created_at"] = utcnow()
            await self.accounts.insert(doc)
        return {"channel_id": doc["channel_id"], "channel_name": doc["channel_name"], "connected": True}

    async def disconnect(self) -> None:
        existing = await self.accounts.get_any()
        if existing:
            await self.accounts.update_by_id(
                existing["_id"],
                {
                    "connected": False,
                    "encrypted_oauth_credentials": None,
                    "token_expiry": None,
                    "updated_at": utcnow(),
                },
            )

    async def status(self) -> dict[str, Any]:
        account = await self.accounts.get_any()
        configured = bool(self.settings.youtube_client_id and self.settings.youtube_client_secret)
        if not account:
            return {"configured": configured, "connected": False, "channel": None}
        return {
            "configured": configured,
            "connected": bool(account.get("connected")),
            "channel": {
                "channel_id": account.get("channel_id"),
                "channel_name": account.get("channel_name"),
                "token_expiry": account.get("token_expiry").isoformat() if account.get("token_expiry") else None,
            },
        }

    async def _credentials(self) -> Credentials:
        account = await self.accounts.get_active()
        if not account or not account.get("encrypted_oauth_credentials"):
            raise AppError("YouTube channel is not connected", status_code=400, code="youtube_disconnected")
        data = json.loads(decrypt_secret(account["encrypted_oauth_credentials"]))
        credentials = Credentials(
            token=data.get("token"),
            refresh_token=data.get("refresh_token"),
            token_uri=data.get("token_uri") or "https://oauth2.googleapis.com/token",
            client_id=data.get("client_id") or self.settings.youtube_client_id,
            client_secret=data.get("client_secret") or self.settings.youtube_client_secret,
            scopes=data.get("scopes") or SCOPES,
        )
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            data["token"] = credentials.token
            data["expiry"] = credentials.expiry.isoformat() if credentials.expiry else None
            await self.accounts.update_by_id(
                account["_id"],
                {
                    "encrypted_oauth_credentials": encrypt_secret(json.dumps(data)),
                    "token_expiry": credentials.expiry.replace(tzinfo=timezone.utc) if credentials.expiry else None,
                    "updated_at": utcnow(),
                },
            )
        return credentials

    async def upload_video(
        self,
        *,
        file_path: str,
        title: str,
        description: str,
        tags: list[str],
        privacy: str,
        publish_at: Optional[datetime] = None,
        existing_video_id: Optional[str] = None,
    ) -> dict[str, Any]:
        if existing_video_id:
            return {
                "youtube_video_id": existing_video_id,
                "youtube_url": f"https://www.youtube.com/shorts/{existing_video_id}",
                "reused": True,
            }
        credentials = await self._credentials()
        youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        status: dict[str, Any] = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
        if publish_at:
            if publish_at.tzinfo is None:
                publish_at = publish_at.replace(tzinfo=timezone.utc)
            status["privacyStatus"] = "private"
            status["publishAt"] = publish_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        body = {
            "snippet": {
                "title": title[:100],
                "description": description[:4900],
                "tags": tags[:30],
                "categoryId": "27",
            },
            "status": status,
        }
        media = MediaFileUpload(file_path, mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        try:
            while response is None:
                _, response = request.next_chunk()
        except HttpError as exc:
            raise _map_youtube_error(exc) from exc
        return {
            "youtube_video_id": response["id"],
            "youtube_url": f"https://www.youtube.com/shorts/{response['id']}",
            "privacy": status["privacyStatus"],
            "publish_at": status.get("publishAt"),
        }

    async def upload_thumbnail(self, youtube_video_id: str, thumbnail_path: str) -> None:
        credentials = await self._credentials()
        youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        try:
            youtube.thumbnails().set(videoId=youtube_video_id, media_body=MediaFileUpload(thumbnail_path)).execute()
        except HttpError as exc:
            raise _map_youtube_error(exc) from exc

    async def video_analytics(self, youtube_video_id: str) -> dict[str, Any]:
        credentials = await self._credentials()
        youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        try:
            response = youtube.videos().list(part="statistics,status", id=youtube_video_id).execute()
        except HttpError as exc:
            raise _map_youtube_error(exc) from exc
        items = response.get("items") or []
        if not items:
            return {"available": False, "reason": "Video statistics were not returned"}
        stats = items[0].get("statistics") or {}
        return {
            "available": True,
            "views": int(stats["viewCount"]) if "viewCount" in stats else None,
            "likes": int(stats["likeCount"]) if "likeCount" in stats else None,
            "comments": int(stats["commentCount"]) if "commentCount" in stats else None,
            "watch_time": None,
            "watch_time_note": "Watch time requires YouTube Analytics API access, which is not enabled by default.",
        }


def _map_youtube_error(exc: HttpError) -> AppError:
    status = getattr(exc.resp, "status", 500)
    message = str(exc)
    retryable = status in {408, 429, 500, 502, 503, 504}
    if status == 403 and "quota" in message.lower():
        return AppError("YouTube API quota exceeded", status_code=429, code="youtube_quota", details={"retryable": True})
    if status in {401, 403} and "auth" in message.lower():
        return AppError("YouTube OAuth token expired or invalid", status_code=401, code="youtube_oauth", details={"retryable": False})
    return AppError(f"YouTube API error: {message}", status_code=502, code="youtube_api", details={"retryable": retryable, "status": status})
