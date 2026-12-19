# Architecture

Telugu Tech Shorts AI is a self-hosted stack with independent services on a private Docker network named `telugu-tech-network`.

```
Browser
  -> Nginx / React frontend
    -> FastAPI backend
      -> MongoDB
      -> Worker (durable MongoDB job queue)
      -> Scheduler
      -> Ollama
      -> FFmpeg / Pillow
      -> YouTube Data API
      -> Persistent host storage
```

## Services

- `frontend`: production React build served by Nginx. Proxies `/api` to FastAPI.
- `backend`: FastAPI application, authentication, metadata, streaming, and job creation.
- `worker`: claims queued jobs, generates scripts, voice, animation, thumbnails, and optional uploads.
- `scheduler`: creates generation jobs ahead of the 09:00, 14:00, and 20:00 Asia/Kolkata publishing slots.
- `mongodb`: authenticated database. Not published to the host.
- `ollama`: optional local LLM. Enable with `docker compose --profile ollama up -d`.

## Job stages

PENDING → TOPIC_SELECTED → SCRIPT_GENERATED → VOICE_GENERATED → VIDEO_RENDERED → THUMBNAIL_GENERATED → VIDEO_VALIDATED → UPLOAD_QUEUED → UPLOADING → SCHEDULED / PUBLISHED / FAILED

Jobs survive process restarts because they are stored in MongoDB. Stale running jobs are recovered after the configured timeout.
