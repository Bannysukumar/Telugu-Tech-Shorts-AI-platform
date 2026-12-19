# API

Base path: `/api/v1`

Authentication uses a Bearer access token. Refresh tokens are stored in an HTTP-only cookie and rotated on every refresh. Cookie refresh requires the `X-CSRF-Token` header.

## Auth

- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`

## Dashboard

- `GET /dashboard/stats`
- `GET /dashboard/charts`
- `GET /dashboard/recent-videos`

## Videos

- `GET /videos`
- `GET /videos/{id}`
- `POST /videos/generate`
- `PUT /videos/{id}`
- `DELETE /videos/{id}`
- `POST /videos/{id}/regenerate-script`
- `POST /videos/{id}/regenerate-voice`
- `POST /videos/{id}/regenerate-video`
- `POST /videos/{id}/schedule`
- `POST /videos/{id}/publish`
- `POST /videos/{id}/retry-upload`
- `GET /videos/{id}/stream`
- `GET /videos/{id}/download`

Generation returns immediately with a job ID. Progress is available at `GET /jobs/{id}/progress` as Server-Sent Events.

## Other resources

- Jobs, topics, categories, YouTube, scheduler, settings, analytics, and activity logs follow the same `/api/v1` prefix.
- `GET /health` and `GET /ready` are public health checks.

Errors use:

```json
{"error": {"code": "not_found", "message": "Video not found", "details": null}}
```
