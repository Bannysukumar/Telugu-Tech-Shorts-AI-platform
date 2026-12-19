# Database

Database name: `telugu_tech_shorts`

All timestamps are stored in UTC. The UI displays Asia/Kolkata.

## Collections

- `users`
- `videos`
- `topics`
- `categories`
- `jobs`
- `youtube_accounts`
- `settings`
- `activity_logs`
- `daily_analytics`
- `refresh_tokens`
- `login_attempts`
- `schedule_executions`
- `script_versions`
- `worker_status`
- `upload_intents`
- `oauth_states`
- `scheduler_state`

## Indexes

Created automatically at startup:

- unique user email
- unique topic hash
- video generation status
- video publishing status
- YouTube video ID
- scheduled publication date
- created date
- job status

ObjectIds are validated at the API boundary and serialized as strings.
