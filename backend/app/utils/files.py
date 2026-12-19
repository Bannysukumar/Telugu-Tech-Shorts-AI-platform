import os
import re
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError

SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")
ALLOWED_SUBDIRS = {
    "videos",
    "thumbnails",
    "audio",
    "scripts",
    "subtitles",
    "temp",
    "logs",
    "backups",
}


def storage_root() -> Path:
    root = get_settings().storage_path
    root.mkdir(parents=True, exist_ok=True)
    for name in ALLOWED_SUBDIRS:
        (root / name).mkdir(parents=True, exist_ok=True)
    return root


def new_asset_id() -> str:
    return uuid.uuid4().hex


def asset_path(kind: str, asset_id: str, extension: str) -> Path:
    if kind not in ALLOWED_SUBDIRS:
        raise AppError("Invalid storage category", status_code=400, code="invalid_storage")
    if not SAFE_NAME.match(asset_id):
        raise AppError("Invalid asset identifier", status_code=400, code="invalid_asset")
    ext = extension.lstrip(".").lower()
    if not SAFE_NAME.match(ext):
        raise AppError("Invalid file extension", status_code=400, code="invalid_extension")
    path = (storage_root() / kind / f"{asset_id}.{ext}").resolve()
    _assert_within_storage(path)
    return path


def resolve_stored_path(relative_or_absolute: str | None) -> Path:
    if not relative_or_absolute:
        raise NotFoundError("File path is missing")
    candidate = Path(relative_or_absolute)
    if not candidate.is_absolute():
        candidate = storage_root() / candidate
    resolved = candidate.resolve()
    _assert_within_storage(resolved)
    return resolved


def relative_storage_path(path: Path) -> str:
    resolved = path.resolve()
    _assert_within_storage(resolved)
    return str(resolved.relative_to(storage_root())).replace("\\", "/")


def _assert_within_storage(path: Path) -> None:
    root = storage_root()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise AppError("Invalid file path", status_code=400, code="path_traversal") from exc


def file_exists(path_value: str | None) -> bool:
    if not path_value:
        return False
    try:
        return resolve_stored_path(path_value).is_file()
    except (AppError, NotFoundError):
        return False


def delete_if_exists(path_value: str | None) -> None:
    if not path_value:
        return
    try:
        path = resolve_stored_path(path_value)
    except (AppError, NotFoundError):
        return
    if path.is_file():
        path.unlink()


def disk_usage() -> dict:
    root = storage_root()
    usage = os.statvfs(root) if hasattr(os, "statvfs") else None
    if usage:
        total = usage.f_frsize * usage.f_blocks
        free = usage.f_frsize * usage.f_bavail
        used = total - free
    else:
        import shutil

        stats = shutil.disk_usage(root)
        total, used, free = stats.total, stats.used, stats.free
    generated = 0
    videos_dir = root / "videos"
    if videos_dir.exists():
        generated = len([p for p in videos_dir.glob("*.mp4")])
    return {
        "total_bytes": total,
        "used_bytes": used,
        "free_bytes": free,
        "generated_video_count": generated,
        "storage_root": str(root),
    }
