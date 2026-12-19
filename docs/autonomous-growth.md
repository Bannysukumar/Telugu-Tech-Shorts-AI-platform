# Autonomous YouTube Shorts Growth Engine

## Implemented features

- Topic discovery from RSS (Hacker News, Dev.to, GitHub Blog), GitHub Search API, Google Trends India RSS (when reachable), and YouTube Search API when OAuth is connected
- Evergreen educational fallback when external sources return no evidence (never invents “trending” claims)
- Topic scoring 0–100 with explainable components and diversity penalties
- Automatic category rotation with performance-weighted allocation
- Retention-focused Telugu script generation (3 hooks, 3 titles, thumbnail guidance)
- Quality gate before upload (score + critical checks)
- Publishing-time optimizer with provisional IST slots and safety buffers
- Generation deadlines tied to publish slots
- Analytics collection from YouTube Data API statistics + learning insights
- Autonomous scheduler cycle: research → score → select → generate → validate → schedule/publish → learn
- Dashboard section **Autonomous Growth** with 7 pages

## Required API credentials

| Credential | Purpose | Required? |
|---|---|---|
| Existing YouTube OAuth (`YOUTUBE_CLIENT_ID` / `YOUTUBE_CLIENT_SECRET`) | Upload, schedule, search, video statistics | Yes for publish/learn |
| Ollama (shared) | Script generation | Yes |
| Edge TTS | Voice | Yes (default) |
| Google Trends / RSS / GitHub | Discovery | No auth for public endpoints; degrade gracefully if blocked |

Optional later: YouTube Analytics API scope for average view duration / viewed vs swiped. Current learning uses Data API `statistics` only and labels missing metrics clearly.

## Safety rules enforced

- No fake engagement
- No invented trend claims
- Duplicate topic/upload prevention
- Quality gate blocks corrupt or incomplete uploads
- Copyright disclaimer: automated checks do not guarantee clearance

## Deployment commands

From `/opt/telugu-tech-shorts-ai` after syncing code:

```bash
docker compose build tts-api tts-worker tts-scheduler tts-frontend
docker compose up -d tts-api tts-worker tts-scheduler tts-frontend
```

Do not restart shared `ollama` or unrelated containers.

## Default controls

- Daily target: 3 Shorts
- Publish slots (IST): 09:00, 14:00, 20:00 (provisional until learned)
- Safety buffer: 30 minutes
- Generation lead: 90 minutes
- Quality threshold: 70
- Research cadence: every 360 minutes
- Subtitles: enabled (Telugu, speech-synced SRT; burned when `subtitles_enabled` is true)

## Limitations

- Google Trends RSS may be geo/rate limited; system falls back without claiming trends
- GitHub Search may hit unauthenticated rate limits
- Watch-time / swipe-away metrics need YouTube Analytics API (not enabled by default)
- Thumbnail “variations” currently store headline + design instructions; multi-image A/B rendering can be extended later
- External research never replaces technical accuracy rules in the script generator
