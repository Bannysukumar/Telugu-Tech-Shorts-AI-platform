import hashlib
import re
import unicodedata


_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^\w\s]+", re.UNICODE)


def normalize_topic(title: str) -> str:
    text = unicodedata.normalize("NFKC", title or "")
    text = text.strip().lower()
    text = _NON_ALNUM.sub(" ", text)
    text = _WHITESPACE.sub(" ", text)
    return text.strip()


def topic_hash(title: str) -> str:
    normalized = normalize_topic(title)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def safe_slug(value: str, fallback: str = "item") -> str:
    text = normalize_topic(value).replace(" ", "-")
    text = re.sub(r"[^a-z0-9\-]+", "", text)
    return text[:80] or fallback
