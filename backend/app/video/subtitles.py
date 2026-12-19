from pathlib import Path


def _ts(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, rem = divmod(millis, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def wrap_subtitle(text: str, max_chars: int = 28) -> str:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = word if not current else f"{current} {word}"
        if len(trial) <= max_chars:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
        if len(lines) == 2:
            break
    if current and len(lines) < 2:
        lines.append(current)
    return "\n".join(lines[:2])


def build_srt_from_sentences(narration: str, duration: float) -> str:
    raw_parts = []
    for chunk in narration.replace("!", ".").replace("?", ".").split("."):
        text = chunk.strip()
        if text:
            raw_parts.append(text)
    if not raw_parts:
        raw_parts = [narration.strip() or "Telugu Tech Shorts"]
    weights = [max(len(part), 8) for part in raw_parts]
    total = sum(weights)
    cursor = 0.0
    blocks = []
    for index, part in enumerate(raw_parts, start=1):
        span = duration * (weights[index - 1] / total)
        start = cursor
        end = duration if index == len(raw_parts) else min(duration, cursor + span)
        blocks.append(f"{index}\n{_ts(start)} --> {_ts(end)}\n{wrap_subtitle(part)}\n")
        cursor = end
    return "\n".join(blocks)


def build_srt_from_words(word_timings: list[dict], fallback_narration: str, duration: float) -> tuple[str, str]:
    if not word_timings:
        return build_srt_from_sentences(fallback_narration, duration), "sentence"
    lines = []
    bucket: list[str] = []
    start = None
    index = 1
    last_end = 0.0
    for item in word_timings:
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        offset = float(item.get("offset") or 0)
        dur = float(item.get("duration") or 0.25)
        if start is None:
            start = offset
        bucket.append(text)
        last_end = offset + dur
        joined = " ".join(bucket)
        if len(joined) >= 26 or text.endswith((".", "!", "?", "।")):
            lines.append(f"{index}\n{_ts(start)} --> {_ts(last_end)}\n{wrap_subtitle(joined)}\n")
            index += 1
            bucket = []
            start = None
    if bucket and start is not None:
        lines.append(f"{index}\n{_ts(start)} --> {_ts(max(last_end, duration))}\n{wrap_subtitle(' '.join(bucket))}\n")
    if not lines:
        return build_srt_from_sentences(fallback_narration, duration), "sentence"
    return "\n".join(lines), "word"


def write_srt(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path
