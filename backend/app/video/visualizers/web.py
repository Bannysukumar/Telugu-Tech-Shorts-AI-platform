from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed, rounded_rect
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, panel


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.accent_two)
    draw_mixed(draw, "Web / API · request → response", x1 + 36, y1 + 28, 30, theme.accent_two, bold=True)
    progress = ease(t)

    # Phone / client
    px, py = x1 + 70, y1 + 160
    rounded_rect(draw, (px, py, px + 240, py + 420), 34, (10, 18, 36, 255), (*theme.accent_two, 220), 4)
    rounded_rect(draw, (px + 20, py + 40, px + 220, py + 340), 16, (*theme.card, 255))
    draw_mixed(draw, "App", px + 80, py + 120, 30, theme.accent_two, bold=True)
    draw_mixed(draw, "GET /weather", px + 36, py + 190, 24, theme.text, bold=True)
    draw_mixed(draw, "city=Hyd", px + 55, py + 240, 24, theme.muted, bold=True)

    # API cloud
    cx, cy = x1 + 400, y1 + 260
    draw.ellipse((cx, cy + 40, cx + 150, cy + 150), fill=theme.accent)
    draw.ellipse((cx + 60, cy, cx + 230, cy + 140), fill=theme.accent_two)
    draw.ellipse((cx + 140, cy + 36, cx + 300, cy + 160), fill=theme.accent)
    draw_mixed(draw, "API", cx + 110, cy + 70, 34, theme.background, bold=True)

    # Server / DB
    sx, sy = x2 - 300, y1 + 200
    panel(draw, (sx, sy, sx + 240, sy + 320), theme, theme.success)
    draw_mixed(draw, "Server", sx + 60, sy + 40, 30, theme.text, bold=True)
    draw_mixed(draw, "DB lookup", sx + 45, sy + 120, 26, theme.muted, bold=True)
    draw_mixed(draw, '{"temp":31}' if progress > 0.65 else "…", sx + 40, sy + 200, 28, theme.success, bold=True)

    # Animated packet
    path_start = px + 240
    path_end = sx
    packet_x = path_start + int((path_end - path_start) * min(1.0, progress * 1.1))
    packet_y = y1 + 340
    draw.rounded_rectangle((packet_x, packet_y, packet_x + 90, packet_y + 50), radius=12, fill=theme.highlight)
    draw_mixed(draw, "JSON", packet_x + 14, packet_y + 10, 24, theme.background, bold=True)
    draw.line((path_start, packet_y + 25, path_end, packet_y + 25), fill=(*theme.accent, 120), width=4)

    # Response card on phone
    if progress > 0.75:
        draw_mixed(draw, "31°C", px + 70, py + 280, 36, theme.highlight, bold=True)

    caption_strip(draw, body or topic, (x1, y1, x2, y2 - 20), theme)
