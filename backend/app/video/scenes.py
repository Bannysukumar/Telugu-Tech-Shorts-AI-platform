from PIL import ImageDraw

from app.video.draw import (
    draw_centered_text,
    draw_grid,
    draw_mixed,
    draw_progress,
    wrap_text,
    ease_out,
    measure_mixed,
    new_canvas,
    pick_font,
    rounded_rect,
)
from app.video.theme import Theme, get_theme
from app.video.visualizers import draw_visualization, resolve_visual_type


def _spoken_steps(text: str, limit: int = 3) -> list[str]:
    raw = (text or "").replace("।", ".").replace("?", ".").replace("!", ".")
    parts = [part.strip(" .") for part in raw.split(".") if part.strip(" .")]
    if len(parts) < 2:
        parts = [part.strip() for part in (text or "").split(",") if part.strip()]
    return parts[:limit]


class SceneRenderer:
    def __init__(self, width: int, height: int, theme: Theme | None = None):
        self.width = width
        self.height = height
        self.theme = theme or get_theme()

    def render(self, scene: dict, t: float, global_progress: float, visual: str, code_text: str, category: str = ""):
        image = new_canvas(self.width, self.height, self.theme)
        draw_grid(image, self.theme, offset=int(t * 40))
        draw = ImageDraw.Draw(image, "RGBA")
        kind = scene.get("type", "explanation")
        heading = scene.get("heading") or ""
        body = scene.get("body") or ""
        topic = scene.get("topic") or heading
        category = category or scene.get("category") or ""
        visual_type = scene.get("visual_type") or resolve_visual_type(category, kind, topic, body)
        appear = ease_out(min(1.0, t * 2.2))

        self._brand_bar(draw, global_progress)

        # Dominant animated visualization — never caption-only.
        if kind == "end":
            self._end(draw, heading, body, appear)
        elif kind == "summary":
            self._summary_with_visual(draw, heading, body, appear, t, visual_type, topic, category, code_text)
        else:
            draw_visualization(
                draw,
                theme=self.theme,
                width=self.width,
                height=self.height,
                visual_type=visual_type,
                scene_type=kind,
                t=t,
                topic=topic or heading,
                body=body,
                code_text=code_text or body,
            )
            self._narration_card(draw, heading, body, kind)
        return image

    def _brand_bar(self, draw: ImageDraw.ImageDraw, progress: float) -> None:
        theme = self.theme
        draw.rectangle((0, 0, self.width, 16), fill=theme.accent)
        font = pick_font("Telugu Tech Shorts", 26, bold=True)
        draw.text((72, 36), "TELUGU TECH SHORTS", font=font, fill=theme.accent_two)
        draw_progress(draw, 72, 84, self.width - 144, 10, progress, theme)

    def _narration_card(self, draw, heading: str, body: str, kind: str) -> None:
        """Compact bottom card — supporting text only, never the sole visual."""
        theme = self.theme
        y1, y2 = self.height - 380, self.height - 70
        rounded_rect(draw, (56, y1, self.width - 56, y2), 28, (*theme.background_alt, 235), (*theme.accent, 160), 2)
        label = heading or kind.replace("_", " ").title()
        draw_mixed(draw, label[:48], 88, y1 + 28, 28, theme.accent_two, bold=True)
        text = body or ""
        font = pick_font(text, 30)
        lines = wrap_text(text, font, self.width - 200, draw)[:3]
        y = y1 + 80
        for line in lines:
            draw_mixed(draw, line, 88, y, 30, theme.text)
            y += 42

    def _summary_with_visual(self, draw, heading, body, appear, t, visual_type, topic, category, code_text) -> None:
        draw_visualization(
            draw,
            theme=self.theme,
            width=self.width,
            height=self.height,
            visual_type=visual_type,
            scene_type="summary",
            t=t,
            topic=topic or heading,
            body=body,
            code_text=code_text,
        )
        self._narration_card(draw, heading or "గుర్తుంచుకోండి", body, "summary")

    def _end(self, draw, heading, body, appear) -> None:
        theme = self.theme
        rounded_rect(draw, (72, 280, self.width - 72, 1280), 40, (*theme.card, 242), (*theme.accent, 220), 4)
        draw_centered_text(draw, heading or "Follow", 400, pick_font(heading or "Follow", 52, bold=True), theme.text, self.width, self.width - 180, bold=True)
        draw_centered_text(draw, body, 620, pick_font(body, 36), theme.muted, self.width, self.width - 200)
        draw_centered_text(draw, "Telugu Tech Shorts", 1040, pick_font("brand", 34, bold=True), theme.accent_two, self.width, bold=True)
