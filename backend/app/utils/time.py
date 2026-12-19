from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(value: datetime | None) -> datetime | None:
    """Normalize Mongo/naive datetimes so comparisons never raise TypeError."""
    if value is None:
        return None
    if getattr(value, "tzinfo", None) is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def to_app_tz(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    value = ensure_utc(value)
    assert value is not None
    return value.astimezone(ZoneInfo(get_settings().app_timezone))


def isoformat_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    value = ensure_utc(value)
    assert value is not None
    return value.isoformat()


def parse_hhmm(value: str) -> tuple[int, int]:
    parts = value.split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid time '{value}', expected HH:MM")
    hour = int(parts[0])
    minute = int(parts[1])
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        raise ValueError(f"Invalid time '{value}'")
    return hour, minute
