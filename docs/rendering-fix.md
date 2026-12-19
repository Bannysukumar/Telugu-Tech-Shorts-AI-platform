# Video rendering fix report

## Root causes

1. **Captions dominated the canvas** — burned ASS subtitles used wrong PlayRes historically, and scenes were mostly large text cards. Viewers saw “captions only.”
2. **No category visualizers** — Programming / Git / Blockchain / AI / Security / Web lacked dedicated animated demos; generic cards were reused.
3. **Validation was stream-only** — FFprobe success did not prove non-blank visuals.
4. **Preview played files while status said processing** — `generation_status` could stay `processing` after publish; preview did not gate on real completion.
5. **Progress was coarse** — no per-scene / per-frame reporting during the FFmpeg raw frame loop.

## Files changed (high level)

- `backend/app/video/visualizers/*` — programming, git, blockchain, ai, security, web, general
- `backend/app/video/scenes.py` — visualizers are the primary canvas; narration is a bottom support card
- `backend/app/video/scene_plan.py` — scene metadata (`visual_type`, animation, elements)
- `backend/app/video/engine.py` — progress callback, contact sheet, category-aware render
- `backend/app/video/validator.py` — sampled-frame luminance / variance checks + contact sheet writer
- `backend/app/workers/pipeline.py` — `asyncio.to_thread` render + live progress; completed status on publish
- `backend/app/api/diagnostics.py` + `services/diagnostics_service.py`
- `frontend` — `VideoPlayer`, `RenderingDiagnosticsPage`, preview gates on processing

## Tests executed

```bash
cd backend
.venv/Scripts/python.exe -m pytest tests/test_visualizers.py tests/test_media_pipeline.py -q
```

Visualizer suite renders and inspects sample MP4s for:

1. Python loop  
2. Git commit  
3. Blockchain transaction  
4. AI neural network  
5. API request/response  

Each sample asserts non-blank frames, visual variance, scene count, and contact sheet output.

## Deploy on aaPanel

```bash
cd /opt/telugu-tech-shorts-ai
# sync updated backend/app and frontend/src first
docker compose build tts-api tts-worker tts-scheduler tts-frontend
docker compose up -d tts-api tts-worker tts-scheduler tts-frontend

# fix any already-published video stuck on processing
docker exec -e PYTHONPATH=/app -w /app tts-backend python - <<'PY'
import asyncio
from app.database.mongo import connect_mongo, close_mongo
from app.utils.time import utcnow
async def main():
    db = await connect_mongo()
    r = await db.videos.update_many(
        {"publishing_status": {"$in": ["published", "scheduled"]}, "generation_status": {"$ne": "completed"}},
        {"$set": {"generation_status": "completed", "updated_at": utcnow()}},
    )
    print(r.matched_count, r.modified_count)
    await close_mongo()
asyncio.run(main())
PY
```

Then open **Rendering Diagnostics** and click **Render sample video**, or regenerate animation on an existing video.

## Remaining limitations

- Background music bed is not yet mixed (TTS voice + captions are wired; music is settings-ready but not auto-composed).
- Playwright HTML renderer is optional and not enabled; Pillow + FFmpeg is the production path.
- Local Windows Pillow may lack RAQM; production Linux image with `libraqm` is preferred for mixed Telugu/English glyphs.
