JOB_STAGES = [
    "PENDING",
    "TOPIC_SELECTED",
    "SCRIPT_GENERATED",
    "VOICE_GENERATED",
    "VIDEO_RENDERED",
    "THUMBNAIL_GENERATED",
    "VIDEO_VALIDATED",
    "UPLOAD_QUEUED",
    "UPLOADING",
    "SCHEDULED",
    "PUBLISHED",
    "FAILED",
]

GENERATION_STATUSES = [
    "pending",
    "processing",
    "completed",
    "failed",
]

PUBLISHING_STATUSES = [
    "draft",
    "scheduled",
    "uploading",
    "published",
    "failed",
    "cancelled",
]

JOB_TYPES = [
    "generate_video",
    "regenerate_script",
    "regenerate_voice",
    "regenerate_animation",
    "regenerate_video",
    "upload_video",
    "retry_upload",
]
