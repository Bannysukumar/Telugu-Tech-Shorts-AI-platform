from fastapi import APIRouter, Depends, File, Query, Request, UploadFile

from app.api.deps import get_current_user
from app.api.media import range_file_response
from app.core.exceptions import AppError
from app.schemas.video import GenerateVideoRequest, ScheduleVideoRequest, VideoListQuery, VideoUpdateRequest
from app.services.activity import log_activity
from app.services.video_service import VideoService
from app.utils.files import asset_path, relative_storage_path
from app.youtube.client import YouTubeServiceClient

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("")
async def list_videos(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    category: str | None = None,
    generation_status: str | None = None,
    publishing_status: str | None = None,
    sort_by: str = "created_at",
    sort_dir: str = "desc",
    user=Depends(get_current_user),
):
    params = VideoListQuery(
        page=page,
        page_size=page_size,
        search=search,
        category=category,
        generation_status=generation_status,
        publishing_status=publishing_status,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )
    return await VideoService().list_videos(params)


@router.post("/generate")
async def generate_video(payload: GenerateVideoRequest, user=Depends(get_current_user)):
    result = await VideoService().create_generation_job(payload, user_id=str(user["_id"]))
    await log_activity("video_generate_requested", f"Queued generation for {result['video']['title']}", user_id=user["_id"], entity_type="video", entity_id=result["video"]["id"])
    return result


@router.get("/{video_id}")
async def get_video(video_id: str, user=Depends(get_current_user)):
    return await VideoService().get_video(video_id)


@router.put("/{video_id}")
async def update_video(video_id: str, payload: VideoUpdateRequest, user=Depends(get_current_user)):
    result = await VideoService().update_metadata(video_id, payload)
    await log_activity("video_edited", f"Updated metadata for {video_id}", user_id=user["_id"], entity_type="video", entity_id=video_id)
    return result


@router.delete("/{video_id}")
async def delete_video(video_id: str, delete_remote: bool = False, user=Depends(get_current_user)):
    await VideoService().delete_record(video_id, delete_remote=delete_remote)
    await log_activity("video_deleted", f"Deleted local video assets for {video_id}", user_id=user["_id"], entity_type="video", entity_id=video_id)
    return {"message": "Local video record and assets deleted. YouTube video was not removed."}


@router.post("/{video_id}/regenerate-script")
async def regenerate_script(video_id: str, user=Depends(get_current_user)):
    return await VideoService().enqueue_regeneration(video_id, "regenerate_script")


@router.post("/{video_id}/regenerate-voice")
async def regenerate_voice(video_id: str, user=Depends(get_current_user)):
    return await VideoService().enqueue_regeneration(video_id, "regenerate_voice")


@router.post("/{video_id}/regenerate-animation")
async def regenerate_animation(video_id: str, user=Depends(get_current_user)):
    return await VideoService().enqueue_regeneration(video_id, "regenerate_animation")


@router.post("/{video_id}/regenerate-video")
async def regenerate_video(video_id: str, user=Depends(get_current_user)):
    return await VideoService().enqueue_regeneration(video_id, "regenerate_video")


@router.post("/{video_id}/schedule")
async def schedule_video(video_id: str, payload: ScheduleVideoRequest, user=Depends(get_current_user)):
    result = await VideoService().schedule(video_id, payload.scheduled_publish_at)
    await log_activity("schedule_changed", f"Scheduled video {video_id}", user_id=user["_id"], entity_type="video", entity_id=video_id)
    return result


@router.post("/{video_id}/publish")
async def publish_video(video_id: str, user=Depends(get_current_user)):
    await log_activity("upload_started", f"Publish requested for {video_id}", user_id=user["_id"], entity_type="video", entity_id=video_id)
    return await VideoService().publish_now(video_id)


@router.post("/{video_id}/retry-upload")
async def retry_upload(video_id: str, user=Depends(get_current_user)):
    return await VideoService().retry_upload(video_id)


@router.post("/{video_id}/cancel-schedule")
async def cancel_schedule(video_id: str, user=Depends(get_current_user)):
    service = VideoService()
    video = await service.videos.find_by_id(__import__("app.utils.ids", fromlist=["parse_object_id"]).parse_object_id(video_id))
    if not video:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Video not found")
    saved = await service.videos.update_by_id(video["_id"], {"publishing_status": "cancelled", "scheduled_publish_at": None})
    return {"video": saved and __import__("app.services.video_service", fromlist=["public_video"]).public_video(saved)}


@router.get("/{video_id}/stream")
async def stream_video(video_id: str, request: Request, user=Depends(get_current_user)):
    path, _ = await VideoService().media_path(video_id, "video")
    return range_file_response(path, request, "video/mp4")


@router.get("/{video_id}/download")
async def download_video(video_id: str, request: Request, user=Depends(get_current_user)):
    path, video = await VideoService().media_path(video_id, "video")
    return range_file_response(path, request, "video/mp4", download_name=f"{video_id}.mp4")


@router.get("/{video_id}/download-audio")
async def download_audio(video_id: str, request: Request, user=Depends(get_current_user)):
    path, _ = await VideoService().media_path(video_id, "audio")
    return range_file_response(path, request, "audio/mpeg", download_name=f"{video_id}.mp3")


@router.get("/{video_id}/download-srt")
async def download_srt(video_id: str, request: Request, user=Depends(get_current_user)):
    path, _ = await VideoService().media_path(video_id, "subtitles")
    return range_file_response(path, request, "application/x-subrip", download_name=f"{video_id}.srt")


@router.get("/{video_id}/thumbnail")
async def thumbnail(video_id: str, request: Request, user=Depends(get_current_user)):
    path, _ = await VideoService().media_path(video_id, "thumbnail")
    return range_file_response(path, request, "image/jpeg")


@router.post("/{video_id}/thumbnail")
async def replace_thumbnail(video_id: str, file: UploadFile = File(...), user=Depends(get_current_user)):
    service = VideoService()
    video = await service.videos.find_by_id(__import__("app.utils.ids", fromlist=["parse_object_id"]).parse_object_id(video_id))
    if not video:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Video not found")
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise AppError("Thumbnail must be JPEG, PNG, or WEBP", status_code=422)
    asset_id = video.get("asset_id") or video_id
    path = asset_path("thumbnails", asset_id, "jpg")
    content = await file.read()
    if len(content) > 5_000_000:
        raise AppError("Thumbnail is too large", status_code=422)
    path.write_bytes(content)
    await service.videos.update_by_id(video["_id"], {"thumbnail_path": relative_storage_path(path)})
    return {"message": "Thumbnail updated"}


@router.get("/{video_id}/analytics")
async def video_analytics(video_id: str, user=Depends(get_current_user)):
    video = await VideoService().get_video(video_id, include_script=False)
    if not video.get("youtube_video_id"):
        return {"available": False, "reason": "Video is not published to YouTube"}
    try:
        return await YouTubeServiceClient().video_analytics(video["youtube_video_id"])
    except Exception as exc:
        return {"available": False, "reason": str(exc)}
