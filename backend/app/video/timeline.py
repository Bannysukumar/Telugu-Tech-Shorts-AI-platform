from app.ai.script_generator import REQUIRED_SECTIONS, scenes_from_script


def _section_texts(script: dict) -> list[tuple[str, str]]:
    items = []
    for name in REQUIRED_SECTIONS:
        text = str(script.get(name, "")).strip()
        if text:
            items.append((name, text))
    return items


def _proportional_windows(sections: list[tuple[str, str]], duration: float) -> dict[str, tuple[float, float]]:
    weights = [max(len(text), 12) for _, text in sections]
    total = sum(weights) or 1
    cursor = 0.0
    windows: dict[str, tuple[float, float]] = {}
    for (name, _), weight in zip(sections, weights):
        span = duration * (weight / total)
        windows[name] = (cursor, min(duration, cursor + span))
        cursor += span
    if sections:
        last = sections[-1][0]
        windows[last] = (windows[last][0], duration)
    return windows


def _word_windows(sections: list[tuple[str, str]], word_timings: list[dict], duration: float) -> dict[str, tuple[float, float]] | None:
    words = [item for item in word_timings if str(item.get("text", "")).strip()]
    if len(words) < 4:
        return None
    joined = ""
    spans: list[tuple[int, int, float, float]] = []
    for item in words:
        token = str(item.get("text", "")).strip()
        start = len(joined)
        joined += token
        end = len(joined)
        offset = float(item.get("offset") or 0)
        word_end = offset + float(item.get("duration") or 0)
        spans.append((start, end, offset, word_end))
        joined += " "
    if not spans:
        return None

    def time_at(char_index: int, end: bool = False) -> float:
        if char_index <= 0:
            return 0.0
        for start, stop, offset, word_end in spans:
            if char_index <= stop:
                return word_end if end else offset
        return duration

    narration = "\n\n".join(text for _, text in sections)
    compact_narration = "".join(narration.split())
    compact_words = "".join(joined.split())
    if not compact_narration or not compact_words:
        return None
    # Word boundaries and script text can differ slightly; scale by spoken coverage.
    scale = len(compact_words) / max(len(compact_narration), 1)
    windows: dict[str, tuple[float, float]] = {}
    cursor = 0
    for name, text in sections:
        compact = "".join(text.split())
        start_char = int(cursor * scale)
        cursor += len(compact)
        end_char = int(cursor * scale)
        start = time_at(start_char, end=False)
        stop = time_at(max(end_char, start_char + 1), end=True)
        windows[name] = (max(0.0, start), min(duration, max(stop, start + 0.4)))
    last = sections[-1][0]
    windows[last] = (windows[last][0], duration)
    return windows


def build_timeline(script: dict, word_timings: list[dict] | None, duration: float) -> list[dict]:
    scenes = script.get("scenes") or []
    if not scenes or not scenes[0].get("section"):
        scenes = scenes_from_script(script)
    sections = _section_texts(script)
    windows = _word_windows(sections, word_timings or [], duration) or _proportional_windows(sections, duration)
    timeline = []
    for scene in scenes:
        section = scene.get("section")
        start, end = windows.get(section, (0.0, duration))
        timeline.append({"start": start, "end": end, "scene": scene})
    if timeline:
        timeline[0]["start"] = 0.0
        timeline[-1]["end"] = duration
        for index in range(1, len(timeline)):
            timeline[index]["start"] = timeline[index - 1]["end"]
            if timeline[index]["end"] < timeline[index]["start"]:
                timeline[index]["end"] = timeline[index]["start"]
    return timeline


def scene_at(timeline: list[dict], now: float) -> tuple[dict, float]:
    if not timeline:
        return {"type": "explanation", "heading": "", "body": ""}, 0.0
    chosen = timeline[-1]
    for item in timeline:
        if item["start"] <= now < item["end"] or item is timeline[-1]:
            chosen = item
            if now < item["end"]:
                break
    span = max(chosen["end"] - chosen["start"], 0.001)
    local_t = max(0.0, min(1.0, (now - chosen["start"]) / span))
    return chosen["scene"], local_t
