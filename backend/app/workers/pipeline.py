import json
import time
from pathlib import Path

from bson import ObjectId

from app.ai.script_generator import ScriptGenerator, narration_from_script
from app.core.exceptions import AppError
from app.database.mongo import get_database
from app.services.activity import log_activity
from app.services.settings_service import SettingsService
from app.utils.files import asset_path, new_asset_id, relative_storage_path, resolve_stored_path
from app.utils.time import utcnow
from app.video.engine import VideoEngine
from app.voice.factory import get_voice_provider
from app.youtube.client import YouTubeServiceClient


class GenerationPipeline:
    def __init__(self, job_service):
        self.jobs = job_service
        self.db = get_database()
        self.settings = SettingsService()

    async def _set_stage(self, job, video_id, stage: str, progress: int, extra_video: dict | None = None) -> None:
        await self.jobs.jobs.heartbeat(job["_id"], progress=progress, stage=stage)
        updates = {"generation_status": "processing", "updated_at": utcnow(), "current_stage": stage}
        if extra_video:
            updates.update(extra_video)
        await self.db.videos.update_one({"_id": video_id}, {"$set": updates})
        await self.jobs.append_log(job["_id"], f"Stage {stage}")

    async def run(self, job: dict) -> None:
        video_id = job["video_id"]
        video = await self.db.videos.find_one({"_id": video_id})
        if not video:
            raise AppError("Video record missing", status_code=404)
        job_type = job["job_type"]
        started = time.time()

        if job_type in {"generate_video", "regenerate_video", "regenerate_script", "regenerate_voice", "regenerate_animation"}:
            await self._generate(job, video, job_type)
        if job_type in {"upload_video", "retry_upload"} or (
            job_type == "generate_video" and (job.get("payload") or {}).get("action") in {"schedule", "publish"}
        ):
            video = await self.db.videos.find_one({"_id": video_id})
            if video and video.get("generation_status") == "completed":
                await self._upload(job, video)

        await self.db.videos.update_one(
            {"_id": video_id},
            {"$set": {"render_seconds": round(time.time() - started, 2), "updated_at": utcnow()}},
        )

    async def _generate(self, job: dict, video: dict, job_type: str) -> None:
        video_id = video["_id"]
        asset_id = video.get("asset_id") or new_asset_id()
        await self.db.videos.update_one({"_id": video_id}, {"$set": {"asset_id": asset_id}})

        await self._set_stage(job, video_id, "TOPIC_SELECTED", 8)
        script = video.get("script")
        if job_type in {"generate_video", "regenerate_video", "regenerate_script"} or not script:
            previous = []
            cursor = self.db.script_versions.find({"topic": video["topic"]}).sort("created_at", -1).limit(3)
            async for item in cursor:
                previous.append(str((item.get("script") or {}).get("explanation", "")))
            generator = ScriptGenerator()
            script = await generator.generate(
                topic=video["topic"],
                category=video["category"],
                difficulty=video.get("difficulty", "beginner"),
                duration_seconds=int(video.get("duration") or 45),
                include_code=bool(video.get("include_code_example", True)),
                previous_explanations=previous,
            )
            version_count = await self.db.script_versions.count_documents({"video_id": video_id})
            script_path = asset_path("scripts", asset_id, "json")
            script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
            await self.db.script_versions.insert_one(
                {
                    "video_id": video_id,
                    "topic": video["topic"],
                    "version": version_count + 1,
                    "script": script,
                    "created_at": utcnow(),
                }
            )
            await self._set_stage(
                job,
                video_id,
                "SCRIPT_GENERATED",
                25,
                {
                    "script": script,
                    "title": script.get("title") or video["title"],
                    "description": script.get("description") or "",
                    "hashtags": script.get("hashtags") or [],
                    "script_path": relative_storage_path(script_path),
                },
            )
        else:
            await self._set_stage(job, video_id, "SCRIPT_GENERATED", 25)

        video = await self.db.videos.find_one({"_id": video_id})
        script = video["script"]
        audio_path = asset_path("audio", asset_id, "mp3")
        word_timings = video.get("word_timings") or []
        if job_type in {"generate_video", "regenerate_video", "regenerate_voice", "regenerate_script"} or not audio_path.exists():
            provider, voice_cfg = await get_voice_provider()
            if video.get("voice"):
                voice_cfg["voice"] = video["voice"]
            result = await provider.synthesize(
                narration_from_script(script),
                audio_path,
                voice=voice_cfg["voice"],
                rate=voice_cfg["rate"],
                volume=voice_cfg["volume"],
            )
            word_timings = result.word_timings
            await self._set_stage(
                job,
                video_id,
                "VOICE_GENERATED",
                45,
                {
                    "audio_path": relative_storage_path(audio_path),
                    "audio_duration": result.duration_seconds,
                    "voice_provider": result.provider,
                    "voice_name": result.voice,
                    "word_timings": word_timings,
                },
            )
        else:
            await self._set_stage(job, video_id, "VOICE_GENERATED", 45)

        width = int(await self.settings.get_value("video_width", 1080) or 1080)
        height = int(await self.settings.get_value("video_height", 1920) or 1920)
        fps = int(await self.settings.get_value("video_fps", 30) or 30)
        bitrate = str(await self.settings.get_value("video_bitrate", "6M") or "6M")
        engine = VideoEngine(width=width, height=height, fps=fps, bitrate=bitrate)
        video_path = asset_path("videos", asset_id, "mp4")
        subtitle_path = asset_path("subtitles", asset_id, "srt")
        thumbnail_path = asset_path("thumbnails", asset_id, "jpg")
        duration_target = int(video.get("duration") or 45)
        validation = engine.render(
            script=script,
            audio_path=resolve_stored_path(relative_storage_path(audio_path)),
            output_video=video_path,
            subtitle_path=subtitle_path,
            thumbnail_path=thumbnail_path,
            category=video["category"],
            template=video.get("animation_template") or "educational_cards",
            word_timings=word_timings,
            burn_subtitles=bool(video.get("enable_subtitles", True)),
            min_duration=8,
            max_duration=75,
        )
        await self._set_stage(
            job,
            video_id,
            "VIDEO_RENDERED",
            75,
            {
                "video_path": relative_storage_path(video_path),
                "subtitle_path": relative_storage_path(subtitle_path),
                "duration": validation["duration"],
                "width": validation["width"],
                "height": validation["height"],
                "fps": fps,
            },
        )
        await self._set_stage(
            job,
            video_id,
            "THUMBNAIL_GENERATED",
            85,
            {"thumbnail_path": relative_storage_path(thumbnail_path)},
        )
        await self._set_stage(
            job,
            video_id,
            "VIDEO_VALIDATED",
            92,
            {
                "generation_status": "completed",
                "validation": validation,
                "error_message": None,
            },
        )
        await log_activity(
            "video_generated",
            f"Generated video '{video.get('title')}'",
            entity_type="video",
            entity_id=str(video_id),
        )

    async def _upload(self, job: dict, video: dict) -> None:
        video_id = video["_id"]
        if video.get("youtube_video_id"):
            await self._set_stage(job, video_id, "PUBLISHED" if video.get("publishing_status") == "published" else "SCHEDULED", 100)
            return
        if not video.get("video_path"):
            raise AppError("Cannot upload because local video is missing", status_code=409)

        mode = (job.get("payload") or {}).get("mode") or video.get("requested_action") or "publish"
        publish_at = video.get("scheduled_publish_at")
        privacy = str(await self.settings.get_value("youtube_default_privacy", "private") or "private")
        intent = {
            "video_id": video_id,
            "status": "intent_recorded",
            "mode": mode,
            "created_at": utcnow(),
        }
        intent_result = await self.db.upload_intents.insert_one(intent)
        await self.db.videos.update_one(
            {"_id": video_id},
            {"$set": {"publishing_status": "uploading", "upload_intent_id": intent_result.inserted_id, "updated_at": utcnow()}},
        )
        await self._set_stage(job, video_id, "UPLOADING", 95)

        client = YouTubeServiceClient()
        tags = [tag.lstrip("#") for tag in (video.get("hashtags") or [])]
        description = video.get("description") or ""
        if video.get("hashtags"):
            description = f"{description}\n\n{' '.join(video['hashtags'])}"
        scheduled = mode == "schedule" and publish_at is not None
        result = await client.upload_video(
            file_path=str(resolve_stored_path(video["video_path"])),
            title=video.get("title") or video.get("topic"),
            description=description,
            tags=tags,
            privacy="private" if scheduled else ("public" if mode == "publish" else privacy),
            publish_at=publish_at if scheduled else None,
            existing_video_id=video.get("youtube_video_id"),
        )
        if video.get("thumbnail_path"):
            try:
                await client.upload_thumbnail(result["youtube_video_id"], str(resolve_stored_path(video["thumbnail_path"])))
            except Exception as exc:
                await self.jobs.append_log(job["_id"], f"Thumbnail upload warning: {exc}")

        updates = {
            "youtube_video_id": result["youtube_video_id"],
            "youtube_url": result.get("youtube_url") or f"https://www.youtube.com/watch?v={result['youtube_video_id']}",
            "updated_at": utcnow(),
        }
        if scheduled:
            updates["publishing_status"] = "scheduled"
            stage = "SCHEDULED"
        else:
            updates["publishing_status"] = "published"
            updates["published_at"] = utcnow()
            stage = "PUBLISHED"
        await self.db.videos.update_one({"_id": video_id}, {"$set": updates})
        await self.db.upload_intents.update_one(
            {"_id": intent_result.inserted_id},
            {"$set": {"status": "completed", "youtube_video_id": result["youtube_video_id"], "completed_at": utcnow()}},
        )
        await self._set_stage(job, video_id, stage, 100)
        await log_activity(
            "upload_completed",
            f"Uploaded video to YouTube as {result['youtube_video_id']}",
            entity_type="video",
            entity_id=str(video_id),
        )
