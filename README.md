# Telugu Tech Shorts AI

Self-hosted platform that generates Telugu educational YouTube Shorts and publishes them on a schedule.

## What it does

- Secure admin dashboard
- Topic library and category rotation
- Ollama Telugu script generation
- Telugu female voice with Edge TTS (`te-IN-ShrutiNeural`)
- Animated 1080x1920 FFmpeg videos with burned-in subtitles
- Persistent MongoDB job queue and daily scheduler
- YouTube OAuth upload, thumbnails, and scheduled publishing

## Quick start

```bash
cp .env.example .env
# edit secrets and SERVER_IP
docker compose up -d --build
docker compose exec backend python -m app.cli create-admin
```

Open `http://SERVER_IP:8080`.

## Documentation

- [Architecture](docs/architecture.md)
- [Database](docs/database.md)
- [API](docs/api.md)
- [YouTube setup](docs/youtube-setup.md)
- [aaPanel deployment](docs/deployment.md)

## Local development without Docker

1. Start MongoDB on `127.0.0.1:27017`.
2. Copy `.env.example` to `.env` and set `MONGODB_URI`, `STORAGE_ROOT=./storage`, `APP_ENV=development`.
3. Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
python -m app.workers.runner
python -m app.scheduler.runner
```

4. Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Tests

```bash
cd backend && pytest -q
cd frontend && npm test -- --run
```

Automated tests mock YouTube publishing. They never upload real videos.

## Important constraints

- MongoDB is internal only.
- There is no public registration and no hardcoded admin password.
- Edge TTS needs internet access and is not guaranteed to stay available.
- OAuth credentials are encrypted at rest.
- Deleting local files never deletes a published YouTube video.
