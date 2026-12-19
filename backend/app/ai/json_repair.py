"""Best-effort repair for imperfect LLM JSON so script generation can continue."""

from __future__ import annotations

import json
import re
from typing import Any


def repair_and_load_json(content: str) -> dict[str, Any]:
    text = (content or "").strip()
    if not text:
        raise ValueError("empty JSON content")
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].lstrip()
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0:
        text = text[start : end + 1] if end > start else text[start:]

    candidates = [text, _strip_trailing_commas(text), _close_truncated(text), _close_truncated(_strip_trailing_commas(text))]
    last_error: Exception | None = None
    for candidate in candidates:
        try:
            data = json.loads(candidate)
            if isinstance(data, dict):
                return data
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue
    raise ValueError(f"unable to parse JSON: {last_error}")


def _strip_trailing_commas(text: str) -> str:
    return re.sub(r",(\s*[}\]])", r"\1", text)


def _close_truncated(text: str) -> str:
    """Close unclosed braces/brackets and a dangling string if the model truncated output."""
    in_string = False
    escape = False
    stack: list[str] = []
    out = []
    for ch in text:
        out.append(ch)
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack and ch == stack[-1]:
            stack.pop()
    if in_string:
        out.append('"')
    while stack:
        out.append(stack.pop())
    return "".join(out)
