# YouTube OAuth setup

1. Open Google Cloud Console and create or select a project.
2. Enable **YouTube Data API v3**.
3. Configure the OAuth consent screen.
4. Create an OAuth client of type **Web application**.
5. Add this authorized redirect URI, replacing the server IP and frontend port:

```
http://SERVER_IP:8080/api/v1/youtube/callback
```

6. Put the client ID and secret in `.env`:

```
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...
YOUTUBE_REDIRECT_URI=http://SERVER_IP:8080/api/v1/youtube/callback
PUBLIC_BASE_URL=http://SERVER_IP:8080
```

7. Restart the stack and open **YouTube Channel** in the admin UI.
8. Click **Connect YouTube** and approve access.

Scheduled videos are uploaded as `private` with a future `publishAt` timestamp. Immediate publishes use the configured default visibility.

OAuth credentials are encrypted with `ENCRYPTION_KEY` before they are stored in MongoDB. They are never returned to the frontend.

Retries reuse an existing `youtube_video_id` when one is already stored, so the same local video is not uploaded twice.
