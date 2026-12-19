from pymongo import ASCENDING, DESCENDING, IndexModel
from pymongo.asynchronous.database import AsyncDatabase


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db.users.create_indexes(
        [
            IndexModel([("email", ASCENDING)], unique=True, name="uniq_users_email"),
            IndexModel([("created_at", DESCENDING)], name="users_created_at"),
        ]
    )
    await db.videos.create_indexes(
        [
            IndexModel([("generation_status", ASCENDING)], name="videos_generation_status"),
            IndexModel([("publishing_status", ASCENDING)], name="videos_publishing_status"),
            IndexModel([("youtube_video_id", ASCENDING)], name="videos_youtube_video_id"),
            IndexModel([("scheduled_publish_at", ASCENDING)], name="videos_scheduled_publish_at"),
            IndexModel([("created_at", DESCENDING)], name="videos_created_at"),
            IndexModel([("topic_id", ASCENDING)], name="videos_topic_id"),
            IndexModel([("category", ASCENDING)], name="videos_category"),
        ]
    )
    await db.topics.create_indexes(
        [
            IndexModel([("topic_hash", ASCENDING)], unique=True, name="uniq_topics_hash"),
            IndexModel([("category_id", ASCENDING)], name="topics_category_id"),
            IndexModel([("is_used", ASCENDING)], name="topics_is_used"),
            IndexModel([("created_at", DESCENDING)], name="topics_created_at"),
        ]
    )
    await db.categories.create_indexes(
        [
            IndexModel([("name", ASCENDING)], unique=True, name="uniq_categories_name"),
            IndexModel([("priority", DESCENDING)], name="categories_priority"),
        ]
    )
    await db.jobs.create_indexes(
        [
            IndexModel([("status", ASCENDING)], name="jobs_status"),
            IndexModel([("video_id", ASCENDING)], name="jobs_video_id"),
            IndexModel([("created_at", DESCENDING)], name="jobs_created_at"),
            IndexModel([("job_type", ASCENDING), ("status", ASCENDING)], name="jobs_type_status"),
            IndexModel([("dedupe_key", ASCENDING)], unique=True, sparse=True, name="uniq_jobs_dedupe_key"),
        ]
    )
    await db.youtube_accounts.create_indexes(
        [
            IndexModel([("channel_id", ASCENDING)], unique=True, sparse=True, name="uniq_youtube_channel_id"),
        ]
    )
    await db.settings.create_indexes(
        [
            IndexModel([("key", ASCENDING)], unique=True, name="uniq_settings_key"),
        ]
    )
    await db.activity_logs.create_indexes(
        [
            IndexModel([("created_at", DESCENDING)], name="activity_created_at"),
            IndexModel([("user_id", ASCENDING)], name="activity_user_id"),
            IndexModel([("action", ASCENDING)], name="activity_action"),
        ]
    )
    await db.daily_analytics.create_indexes(
        [
            IndexModel([("date", ASCENDING)], unique=True, name="uniq_daily_analytics_date"),
        ]
    )
    await db.refresh_tokens.create_indexes(
        [
            IndexModel([("token_hash", ASCENDING)], unique=True, name="uniq_refresh_token_hash"),
            IndexModel([("user_id", ASCENDING)], name="refresh_user_id"),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0, name="refresh_expires_ttl"),
        ]
    )
    await db.login_attempts.create_indexes(
        [
            IndexModel([("key", ASCENDING)], unique=True, name="uniq_login_attempt_key"),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0, name="login_attempts_ttl"),
        ]
    )
    await db.schedule_executions.create_indexes(
        [
            IndexModel([("slot_key", ASCENDING)], unique=True, name="uniq_schedule_slot_key"),
            IndexModel([("created_at", DESCENDING)], name="schedule_created_at"),
        ]
    )
    await db.script_versions.create_indexes(
        [
            IndexModel([("video_id", ASCENDING), ("version", DESCENDING)], name="script_versions_video"),
        ]
    )
    await db.worker_status.create_indexes(
        [
            IndexModel([("worker_id", ASCENDING)], unique=True, name="uniq_worker_id"),
        ]
    )
    await db.topic_discoveries.create_indexes(
        [
            IndexModel([("topic_hash", ASCENDING)], unique=True, name="uniq_topic_discoveries_hash"),
            IndexModel([("status", ASCENDING)], name="topic_discoveries_status"),
            IndexModel([("discovered_at", DESCENDING)], name="topic_discoveries_discovered_at"),
            IndexModel([("score", DESCENDING)], name="topic_discoveries_score"),
        ]
    )
    await db.topic_scores.create_indexes(
        [
            IndexModel([("topic_hash", ASCENDING), ("created_at", DESCENDING)], name="topic_scores_hash_created"),
            IndexModel([("score", DESCENDING)], name="topic_scores_score"),
        ]
    )
    await db.category_performance.create_indexes(
        [
            IndexModel([("category", ASCENDING)], unique=True, name="uniq_category_performance"),
        ]
    )
    await db.content_experiments.create_indexes(
        [
            IndexModel([("video_id", ASCENDING)], name="content_experiments_video"),
            IndexModel([("created_at", DESCENDING)], name="content_experiments_created"),
        ]
    )
    await db.publishing_experiments.create_indexes(
        [
            IndexModel([("created_at", DESCENDING)], name="publishing_experiments_created"),
        ]
    )
    await db.video_analytics.create_indexes(
        [
            IndexModel([("youtube_video_id", ASCENDING)], unique=True, name="uniq_video_analytics_yt"),
            IndexModel([("collected_at", DESCENDING)], name="video_analytics_collected"),
            IndexModel([("category", ASCENDING)], name="video_analytics_category"),
        ]
    )
    await db.growth_insights.create_indexes(
        [
            IndexModel([("generated_at", DESCENDING)], name="growth_insights_generated"),
        ]
    )
    await db.generation_deadlines.create_indexes(
        [
            IndexModel([("slot_key", ASCENDING)], unique=True, name="uniq_generation_deadlines_slot"),
            IndexModel([("publish_at", ASCENDING)], name="generation_deadlines_publish_at"),
            IndexModel([("status", ASCENDING)], name="generation_deadlines_status"),
        ]
    )
    await db.publishing_slots.create_indexes(
        [
            IndexModel([("slot", ASCENDING)], unique=True, name="uniq_publishing_slots"),
        ]
    )
    await db.optimization_history.create_indexes(
        [
            IndexModel([("kind", ASCENDING), ("created_at", DESCENDING)], name="optimization_history_kind"),
            IndexModel([("created_at", DESCENDING)], name="optimization_history_created"),
        ]
    )
