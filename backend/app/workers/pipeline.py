import json
import time
from pathlib import Path

from bson import ObjectId

from app.ai.script_generator import ScriptGenerator, narration_from_script, telugu_ratio
from app.core.exceptions import AppError
from app.database.mongo import get_database
from app.services.activity import log_activity
from app.services.settings_service import SettingsService
from app.utils.files import asset_path, new_asset_id, relative_storage_path, resolve_stored_path
from app.utils.time import ensure_utc, utcnow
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
        updates = {
            "updated_at": utcnow(),
            "current_stage": stage,
            "generation_progress": int(progress),
        }
        # Keep generation_status aligned with the real outcome so published
        # videos never stay stuck on "processing" in the UI.
        if stage in {"PUBLISHED", "SCHEDULED", "VIDEO_VALIDATED"}:
            updates["generation_status"] = "completed"
        elif stage == "QUALITY_GATE_FAILED":
            updates["generation_status"] = "failed"
        elif stage != "UPLOADING":
            updates["generation_status"] = "processing"
        if extra_video:
            updates.update(extra_video)
        await self.db.videos.update_one({"_id": video_id}, {"$set": updates})
        await self.jobs.append_log(job["_id"], f"Stage {stage} ({progress}%)")

    async def run(self, job: dict) -> None:
        video_id = job["video_id"]
        video = await self.db.videos.find_one({"_id": video_id})
        if not video:
            raise AppError("Video record missing", status_code=404)
        job_type = job["job_type"]
        started = time.time()

        if job_type in {"generate_video", "regenerate_video", "regenerate_script", "regenerate_voice", "regenerate_animation"}:
            await self._generate(job, video, job_type)
            # After a successful generate, always book the next IST publish slot
            # unless this job was explicitly "publish now".
            video = await self.db.videos.find_one({"_id": video_id})
            if video and video.get("generation_status") == "completed":
                try:
                    await self._assign_next_publish_slot(job, video)
                except Exception as exc:  # noqa: BLE001
                    # Generation already succeeded — never restart the whole Short for schedule bugs.
                    await self.jobs.append_log(job["_id"], f"Auto-schedule warning: {exc}")
                    await log_activity(
                        "schedule_warning",
                        f"Auto-schedule deferred: {exc}",
                        entity_type="video",
                        entity_id=str(video_id),
                    )

        video = await self.db.videos.find_one({"_id": video_id})
        action = (job.get("payload") or {}).get("action") or (video or {}).get("requested_action")
        if job_type in {"upload_video", "retry_upload"} or (
            job_type in {"generate_video", "regenerate_video"} and action in {"schedule", "publish"}
        ):
            if video and video.get("generation_status") == "completed":
                script = video.get("script") or {}
                if telugu_ratio(str(script.get("narration") or "")) < 0.35:
                    raise AppError("Video was not published because the script failed Telugu validation", status_code=502, code="publish_validation_failed")
                if not (video.get("validation") or {}).get("duration"):
                    raise AppError("Video was not published because render validation is missing", status_code=502, code="publish_validation_failed")
                quality = video.get("quality_gate")
                if not quality:
                    from app.growth.service import GrowthService

                    quality = await GrowthService().evaluate_video_quality(video)
                if not quality.get("passed"):
                    raise AppError(
                        f"Upload blocked by quality gate (score {quality.get('score')})",
                        status_code=502,
                        code="quality_gate_failed",
                    )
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
            await self._set_stage(job, video_id, "SCRIPT_GENERATING", 12)
            await self.jobs.append_log(job["_id"], f"Writing script for: {video.get('topic')}")
            generator = ScriptGenerator()
            script = await generator.generate(
                topic=video["topic"],
                category=video["category"],
                difficulty=video.get("difficulty", "beginner"),
                duration_seconds=int(video.get("duration") or 45),
                include_code=bool(video.get("include_code_example", True)),
                previous_explanations=previous,
            )
            if script.get("fallback_script"):
                await self.jobs.append_log(
                    job["_id"],
                    f"Used guaranteed Telugu fallback script ({script.get('fallback_reason', 'ai_failed')})",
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
            try:
                from app.growth.content_optimizer import generate_content_experiments

                await generate_content_experiments(self.db, video_id, script)
            except Exception as exc:
                await self.jobs.append_log(job["_id"], f"Content experiment warning: {exc}")
            await self._set_stage(
                job,
                video_id,
                "SCRIPT_GENERATED",
                22,
                {
                    "script": script,
                    "script_path": relative_storage_path(script_path),
                },
            )
            # Dedicated viral packaging stage — title, description, hashtags, thumbnail copy.
            from app.growth.content_optimizer import optimize_viral_metadata

            script = optimize_viral_metadata(script, video.get("topic") or "", video.get("category") or "")
            script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
            await self._set_stage(
                job,
                video_id,
                "METADATA_OPTIMIZED",
                28,
                {
                    "script": script,
                    "title": script.get("selected_title") or script.get("title") or video["title"],
                    "telugu_title": script.get("telugu_title"),
                    "description": script.get("description") or "",
                    "hashtags": script.get("hashtags") or [],
                    "keywords": script.get("keywords") or [],
                    "thumbnail_headline": script.get("thumbnail_headline"),
                    "concept_label": script.get("concept_label"),
                    "title_candidates": script.get("title_candidates") or [],
                    "script_path": relative_storage_path(script_path),
                },
            )
            await self.jobs.append_log(
                job["_id"],
                f"Viral metadata ready: {script.get('selected_title')}",
            )
        else:
            await self._set_stage(job, video_id, "SCRIPT_GENERATED", 22)
            video = await self.db.videos.find_one({"_id": video_id})
            script = (video or {}).get("script") or {}
            if script and not script.get("metadata_optimized"):
                from app.growth.content_optimizer import optimize_viral_metadata

                script = optimize_viral_metadata(script, (video or {}).get("topic") or "", (video or {}).get("category") or "")
                await self._set_stage(
                    job,
                    video_id,
                    "METADATA_OPTIMIZED",
                    28,
                    {
                        "script": script,
                        "title": script.get("selected_title") or script.get("title") or (video or {}).get("title"),
                        "description": script.get("description") or "",
                        "hashtags": script.get("hashtags") or [],
                        "keywords": script.get("keywords") or [],
                        "thumbnail_headline": script.get("thumbnail_headline"),
                    },
                )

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
        fps = int(await self.settings.get_value("video_fps", 24) or 24)
        bitrate = str(await self.settings.get_value("video_bitrate", "5M") or "5M")
        frame_stride = int(await self.settings.get_value("video_frame_stride", 2) or 2)
        burn_subtitles = bool(video.get("enable_subtitles", await self.settings.get_value("subtitles_enabled", True)))
        engine = VideoEngine(
            width=width,
            height=height,
            fps=fps,
            bitrate=bitrate,
            frame_stride=frame_stride,
        )
        video_path = asset_path("videos", asset_id, "mp4")
        subtitle_path = asset_path("subtitles", asset_id, "srt")
        thumbnail_path = asset_path("thumbnails", asset_id, "jpg")

        import asyncio

        loop = asyncio.get_running_loop()
        last_report = {"progress": -1}

        async def _on_progress(payload: dict) -> None:
            stage = str(payload.get("stage") or "ANIMATION_RENDERING")
            progress = int(payload.get("progress") or 50)
            extra = {
                "render_progress": {
                    "total_scenes": payload.get("total_scenes"),
                    "current_scene": payload.get("current_scene"),
                    "current_scene_type": payload.get("current_scene_type"),
                    "visual_type": payload.get("visual_type"),
                    "rendered_frames": payload.get("rendered_frames"),
                    "total_frames": payload.get("total_frames"),
                }
            }
            await self._set_stage(job, video_id, stage, progress, extra)

        def on_progress(payload: dict) -> None:
            progress = int(payload.get("progress") or 0)
            if abs(progress - last_report["progress"]) < 2 and payload.get("stage") == "ANIMATION_RENDERING":
                return
            last_report["progress"] = progress
            asyncio.run_coroutine_threadsafe(_on_progress(payload), loop)

        validation = await asyncio.to_thread(
            engine.render,
            script=script,
            audio_path=resolve_stored_path(relative_storage_path(audio_path)),
            output_video=video_path,
            subtitle_path=subtitle_path,
            thumbnail_path=thumbnail_path,
            category=video["category"],
            template=video.get("animation_template") or "educational_cards",
            word_timings=word_timings,
            burn_subtitles=burn_subtitles,
            min_duration=8,
            max_duration=75,
            progress_callback=on_progress,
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
        video = await self.db.videos.find_one({"_id": video_id})
        from app.growth.service import GrowthService

        quality = await GrowthService().evaluate_video_quality(video or {})
        payload = job.get("payload") or {}
        if not quality.get("passed") and not payload.get("quality_rerender_done"):
            await self.jobs.append_log(
                job["_id"],
                f"Quality gate soft-fail (score {quality.get('score')}) — auto re-rendering once",
            )
            await self._set_stage(job, video_id, "ANIMATION_RENDERING", 55, {"error_message": None})
            if video_path.exists():
                video_path.unlink(missing_ok=True)
            if thumbnail_path.exists():
                thumbnail_path.unlink(missing_ok=True)
            validation = await asyncio.to_thread(
                engine.render,
                script=script,
                audio_path=resolve_stored_path(relative_storage_path(audio_path)),
                output_video=video_path,
                subtitle_path=subtitle_path,
                thumbnail_path=thumbnail_path,
                category=video["category"],
                template=video.get("animation_template") or "educational_cards",
                word_timings=word_timings,
                burn_subtitles=burn_subtitles,
                min_duration=8,
                max_duration=75,
                progress_callback=on_progress,
            )
            await self.db.videos.update_one(
                {"_id": video_id},
                {
                    "$set": {
                        "video_path": relative_storage_path(video_path),
                        "subtitle_path": relative_storage_path(subtitle_path),
                        "thumbnail_path": relative_storage_path(thumbnail_path),
                        "duration": validation.get("duration"),
                        "validation": validation,
                        "updated_at": utcnow(),
                    }
                },
            )
            job.setdefault("payload", {})["quality_rerender_done"] = True
            await self.jobs.jobs.update_by_id(job["_id"], {"payload": job["payload"]})
            video = await self.db.videos.find_one({"_id": video_id})
            quality = await GrowthService().evaluate_video_quality(video or {})

        if not quality.get("passed"):
            await self._set_stage(
                job,
                video_id,
                "QUALITY_GATE_FAILED",
                92,
                {
                    "generation_status": "failed",
                    "validation": validation,
                    "quality_gate": quality,
                    "error_message": f"Quality gate failed (score {quality.get('score')})",
                },
            )
            raise AppError(
                f"Quality gate failed with score {quality.get('score')}",
                status_code=502,
                code="quality_gate_failed",
            )
        await self._set_stage(
            job,
            video_id,
            "VIDEO_VALIDATED",
            92,
            {
                "generation_status": "completed",
                "validation": validation,
                "quality_gate": quality,
                "error_message": None,
                "auto_retry": None,
                "generation_progress": 95,
            },
        )
        await log_activity(
            "video_generated",
            f"Generated video '{video.get('title')}'",
            entity_type="video",
            entity_id=str(video_id),
        )

    async def _assign_next_publish_slot(self, job: dict, video: dict) -> None:
        """Book the next free 09:00/14:00/20:00 IST slot right after generation."""
        from app.growth.publishing import next_available_publish_slot

        video_id = video["_id"]
        action = (job.get("payload") or {}).get("action") or video.get("requested_action") or "schedule"
        # Explicit publish-now stays immediate; everything else becomes scheduled.
        if action == "publish":
            return

        existing = ensure_utc(video.get("scheduled_publish_at"))
        now = utcnow()
        if existing and existing > now and action == "schedule":
            job.setdefault("payload", {})["action"] = "schedule"
            await self.jobs.jobs.update_by_id(job["_id"], {"payload": job["payload"]})
            return

        publish_times = await self.settings.get_value("publish_times", ["08:00", "14:00", "20:00"])
        if isinstance(publish_times, str):
            publish_times = [part.strip() for part in publish_times.split(",") if part.strip()]
        slot = await next_available_publish_slot(
            self.db,
            timezone_name=str(await self.settings.get_value("timezone", "Asia/Kolkata") or "Asia/Kolkata"),
            publish_times=publish_times,
            daily_count=int(await self.settings.get_value("daily_video_count", 3) or 3),
            safety_buffer_minutes=int(await self.settings.get_value("publish_safety_buffer_minutes", 30) or 30),
            generate_lead_minutes=int(await self.settings.get_value("generate_lead_minutes", 240) or 240),
            exclude_video_id=video_id,
        )
        if not slot:
            await self.jobs.append_log(job["_id"], "No free publish slot found — leaving as draft")
            return

        publish_at = slot["publish_at"]
        updates = {
            "scheduled_publish_at": publish_at,
            "requested_action": "schedule",
            "publishing_status": "scheduled",
            "publish_slot": slot.get("slot"),
            "publish_slot_key": slot.get("slot_key"),
            "updated_at": utcnow(),
        }
        await self.db.videos.update_one({"_id": video_id}, {"$set": updates})
        job.setdefault("payload", {})["action"] = "schedule"
        job["payload"]["mode"] = "schedule"
        await self.jobs.jobs.update_by_id(job["_id"], {"payload": job["payload"]})
        await self.db.generation_deadlines.update_one(
            {"slot_key": slot["slot_key"]},
            {
                "$set": {
                    **slot,
                    "status": "scheduled",
                    "video_id": video_id,
                    "job_id": job["_id"],
                    "updated_at": utcnow(),
                },
                "$setOnInsert": {"created_at": utcnow()},
            },
            upsert=True,
        )
        await self.db.schedule_executions.update_many(
            {"video_id": video_id},
            {"$set": {"status": "scheduled", "publish_at": publish_at, "slot": slot.get("slot"), "updated_at": utcnow()}},
        )
        await self.jobs.append_log(
            job["_id"],
            f"Auto-scheduled for next slot {slot.get('slot')} ({publish_at.isoformat()})",
        )
        await log_activity(
            "video_scheduled",
            f"Auto-scheduled video for {slot.get('slot')} IST",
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

        tags = [tag.lstrip("#") for tag in (video.get("hashtags") or [])]
        description = video.get("description") or ""
        if video.get("hashtags"):
            description = f"{description}\n\n{' '.join(video['hashtags'])}"
        scheduled = mode in {"schedule", "retry"} and publish_at is not None
        # YouTube rejects past publishAt — overdue slots go live immediately.
        if scheduled and publish_at is not None:
            due_at = ensure_utc(publish_at)
            if due_at and due_at <= utcnow():
                scheduled = False
                mode = "publish"
                await self.jobs.append_log(job["_id"], "Scheduled time already passed — publishing now")
        try:
            client = YouTubeServiceClient()
            result = await client.upload_video(
                file_path=str(resolve_stored_path(video["video_path"])),
                title=video.get("title") or video.get("topic"),
                description=description,
                tags=tags,
                privacy="private" if scheduled else ("public" if mode == "publish" else privacy),
                publish_at=publish_at if scheduled else None,
                existing_video_id=video.get("youtube_video_id"),
            )
        except Exception as exc:
            # Keep the local next-slot booking even if YouTube OAuth/upload is down.
            if scheduled or video.get("scheduled_publish_at"):
                await self.db.videos.update_one(
                    {"_id": video_id},
                    {
                        "$set": {
                            "publishing_status": "scheduled",
                            "generation_status": "completed",
                            "error_message": f"Scheduled locally; YouTube upload pending: {exc}",
                            "updated_at": utcnow(),
                        }
                    },
                )
                await self.db.upload_intents.update_one(
                    {"_id": intent_result.inserted_id},
                    {"$set": {"status": "pending_retry", "error_message": str(exc), "updated_at": utcnow()}},
                )
                await self._set_stage(
                    job,
                    video_id,
                    "SCHEDULED",
                    100,
                    {"generation_status": "completed", "publishing_status": "scheduled"},
                )
                await self.jobs.append_log(job["_id"], f"YouTube upload deferred after schedule: {exc}")
                return
            raise
        if video.get("thumbnail_path"):
            try:
                await client.upload_thumbnail(result["youtube_video_id"], str(resolve_stored_path(video["thumbnail_path"])))
            except Exception as exc:
                await self.jobs.append_log(job["_id"], f"Thumbnail upload warning: {exc}")

        updates = {
            "youtube_video_id": result["youtube_video_id"],
            "youtube_url": result.get("youtube_url") or f"https://www.youtube.com/watch?v={result['youtube_video_id']}",
            "generation_status": "completed",
            "error_message": None,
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
        await self._set_stage(job, video_id, stage, 100, {"generation_status": "completed"})
        await log_activity(
            "upload_completed",
            f"Uploaded video to YouTube as {result['youtube_video_id']}",
            entity_type="video",
            entity_id=str(video_id),
        )
