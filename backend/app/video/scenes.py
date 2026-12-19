from PIL import ImageDraw

from app.video.draw import (
    draw_centered_text,
    draw_grid,
    draw_progress,
    ease_out,
    new_canvas,
    pick_font,
    rounded_rect,
)
from app.video.fonts import load_font, mono_font_path
from app.video.theme import Theme, get_theme


class SceneRenderer:
    def __init__(self, width: int, height: int, theme: Theme | None = None):
        self.width = width
        self.height = height
        self.theme = theme or get_theme()

    def render(self, scene: dict, t: float, global_progress: float, visual: str, code_text: str) -> "Image.Image":
        image = new_canvas(self.width, self.height, self.theme)
        draw_grid(image, self.theme, offset=int(t * 40))
        draw = ImageDraw.Draw(image, "RGBA")
        kind = scene.get("type", "explanation")
        heading = scene.get("heading") or ""
        body = scene.get("body") or ""
        appear = ease_out(min(1.0, t * 2.2))

        self._brand_bar(draw, global_progress)
        if kind == "intro":
            self._intro(draw, heading, body, appear, t)
        elif kind == "title":
            self._title(draw, heading, body, appear)
        elif kind == "diagram":
            self._diagram(draw, heading, body, appear, t, visual)
        elif kind == "code":
            self._code(draw, heading, code_text or body, appear, t, visual)
        elif kind == "summary":
            self._summary(draw, heading, body, appear, t)
        elif kind == "end":
            self._end(draw, heading, body, appear)
        else:
            self._explanation(draw, heading, body, appear, t)
        return image

    def _brand_bar(self, draw: ImageDraw.ImageDraw, progress: float) -> None:
        theme = self.theme
        draw.rectangle((0, 0, self.width, 18), fill=theme.accent)
        draw_progress(draw, 80, self.height - 90, self.width - 160, 16, progress, theme)
        font = pick_font("Telugu Tech Shorts", 28, bold=True)
        draw.text((80, 48), "TELUGU TECH SHORTS", font=font, fill=theme.accent_two)

    def _intro(self, draw, heading, body, appear, t) -> None:
        theme = self.theme
        y = int(520 - (1 - appear) * 80)
        title_font = pick_font(heading or "Learn", 72, bold=True)
        draw_centered_text(draw, heading or "టెక్నాలజీ నేర్చుకుందాం", y, title_font, theme.text, self.width)
        card_y = 860
        rounded_rect(draw, (90, card_y, self.width - 90, card_y + 420), 36, (*theme.card, 230), (*theme.accent, 180), 3)
        body_font = pick_font(body, 42)
        draw_centered_text(draw, body, card_y + 70, body_font, theme.text, self.width, self.width - 240)
        pulse = 18 + int(10 * abs((t * 2) % 2 - 1))
        draw.ellipse((self.width // 2 - pulse, 430, self.width // 2 + pulse, 430 + pulse * 2), fill=theme.highlight)

    def _title(self, draw, heading, body, appear) -> None:
        theme = self.theme
        slide = int((1 - appear) * 120)
        rounded_rect(draw, (70, 280 + slide, self.width - 70, 760 + slide), 40, (*theme.card, 235), (*theme.accent_two, 200), 3)
        font = pick_font(heading, 64, bold=True)
        draw_centered_text(draw, heading, 360 + slide, font, theme.highlight, self.width, self.width - 200)
        body_font = pick_font(body, 40)
        draw_centered_text(draw, body, 860, body_font, theme.text, self.width, self.width - 180)

    def _explanation(self, draw, heading, body, appear, t) -> None:
        theme = self.theme
        font = pick_font(heading, 52, bold=True)
        draw_centered_text(draw, heading, 180, font, theme.accent_two, self.width)
        card_top = 340 + int((1 - appear) * 60)
        rounded_rect(draw, (80, card_top, self.width - 80, 1500), 32, (*theme.card, 230), (*theme.accent, 140), 3)
        body_font = pick_font(body, 42)
        draw_centered_text(draw, body, card_top + 80, body_font, theme.text, self.width, self.width - 220)
        keywords = [word for word in (body or "").split() if word.isascii() and len(word) > 3][:3]
        x = 120
        for index, word in enumerate(keywords):
            glow = 180 + int(50 * abs(((t + index) * 1.4) % 2 - 1))
            rounded_rect(draw, (x, 1560, x + 260, 1640), 20, (*theme.background_alt, 255), (*theme.highlight, glow), 3)
            kfont = pick_font(word, 28, bold=True)
            draw.text((x + 24, 1580), word[:16], font=kfont, fill=theme.highlight)
            x += 280

    def _diagram(self, draw, heading, body, appear, t, visual: str) -> None:
        theme = self.theme
        font = pick_font(heading, 48, bold=True)
        draw_centered_text(draw, heading, 170, font, theme.text, self.width)
        if visual in {"network", "architecture", "cloud"}:
            self._boxes_and_arrows(draw, ["Client", "API", "Service", "DB"], t)
        elif visual in {"blocks"}:
            self._boxes_and_arrows(draw, ["Block 1", "Block 2", "Block 3"], t)
        elif visual in {"neural"}:
            self._neural(draw, t)
        elif visual in {"database"}:
            self._boxes_and_arrows(draw, ["App", "Query", "Index", "Rows"], t)
        elif visual in {"docker"}:
            self._boxes_and_arrows(draw, ["Image", "Container", "Volume"], t)
        elif visual in {"security"}:
            self._boxes_and_arrows(draw, ["User", "Hash", "Verify"], t)
        elif visual in {"flowchart", "terminal"}:
            self._boxes_and_arrows(draw, ["Start", "Process", "Decision", "End"], t)
        else:
            self._boxes_and_arrows(draw, ["Idea", "Concept", "Example"], t)
        body_font = pick_font(body, 36)
        draw_centered_text(draw, body, 1480, body_font, theme.muted, self.width, self.width - 180)

    def _boxes_and_arrows(self, draw, labels: list[str], t: float) -> None:
        theme = self.theme
        count = len(labels)
        top = 360
        gap = 70
        box_h = 130
        for index, label in enumerate(labels):
            local = ease_out(min(1.0, max(0.0, t * 1.6 - index * 0.12)))
            x = 180 + int((1 - local) * 80)
            y = top + index * (box_h + gap)
            rounded_rect(draw, (x, y, self.width - 180, y + box_h), 24, (*theme.card, 240), (*theme.accent_two, 220), 3)
            font = pick_font(label, 40, bold=True)
            draw_centered_text(draw, label, y + 40, font, theme.text, self.width)
            if index < count - 1:
                arrow_y = y + box_h + 10
                progress = (t * 1.8) % 1
                ax = self.width // 2
                draw.line((ax, arrow_y, ax, arrow_y + gap - 20), fill=theme.highlight, width=6)
                tip = arrow_y + int((gap - 30) * progress)
                draw.polygon([(ax - 14, tip), (ax + 14, tip), (ax, tip + 18)], fill=theme.highlight)

    def _neural(self, draw, t: float) -> None:
        theme = self.theme
        layers = [3, 4, 3]
        xs = [220, 540, 860]
        nodes = []
        for li, count in enumerate(layers):
            layer_nodes = []
            for ni in range(count):
                y = 420 + ni * 180
                layer_nodes.append((xs[li], y))
                r = 28
                draw.ellipse((xs[li] - r, y - r, xs[li] + r, y + r), fill=theme.accent if li != 1 else theme.accent_two)
            nodes.append(layer_nodes)
        pulse = int(80 + 120 * abs((t * 1.5) % 2 - 1))
        for a in nodes[0]:
            for b in nodes[1]:
                draw.line((a[0] + 28, a[1], b[0] - 28, b[1]), fill=(*theme.highlight, pulse), width=3)
        for a in nodes[1]:
            for b in nodes[2]:
                draw.line((a[0] + 28, a[1], b[0] - 28, b[1]), fill=(*theme.accent_two, pulse), width=3)

    def _code(self, draw, heading, code_text, appear, t, visual: str) -> None:
        theme = self.theme
        font = pick_font(heading or "Code", 48, bold=True)
        draw_centered_text(draw, heading or "Code example", 170, font, theme.text, self.width)
        rounded_rect(draw, (70, 300, self.width - 70, 1450), 28, (10, 16, 28, 245), (*theme.accent, 180), 3)
        header = "TERMINAL" if visual == "terminal" else "EDITOR"
        draw.rectangle((70, 300, self.width - 70, 370), fill=theme.card)
        draw.text((100, 318), header, font=pick_font(header, 28, bold=True), fill=theme.accent_two)
        mono = load_font(mono_font_path(), 34)
        full = (code_text or "print('hello')").strip()[:420]
        visible_chars = int(len(full) * min(1.0, t * 1.3))
        shown = full[:visible_chars]
        y = 410
        for line in shown.splitlines() or [shown]:
            draw.text((110, y), line[:42], font=mono, fill=theme.success)
            y += 52
        if int(t * 4) % 2 == 0:
            draw.rectangle((110, y, 128, y + 36), fill=theme.highlight)

    def _summary(self, draw, heading, body, appear, t) -> None:
        theme = self.theme
        font = pick_font(heading, 52, bold=True)
        draw_centered_text(draw, heading, 200, font, theme.highlight, self.width)
        points = [part.strip() for part in (body or "").replace("।", ".").split(".") if part.strip()][:4]
        if not points:
            points = [body]
        for index, point in enumerate(points):
            local = ease_out(min(1.0, max(0.0, t * 1.8 - index * 0.15)))
            y = 380 + index * 220
            x = 90 + int((1 - local) * 50)
            rounded_rect(draw, (x, y, self.width - 90, y + 180), 28, (*theme.card, 235), (*theme.success, 200), 3)
            pfont = pick_font(point, 36)
            draw_centered_text(draw, point, y + 50, pfont, theme.text, self.width, self.width - 240)

    def _end(self, draw, heading, body, appear) -> None:
        theme = self.theme
        rounded_rect(draw, (90, 520, self.width - 90, 1280), 40, (*theme.card, 240), (*theme.accent, 220), 4)
        font = pick_font(heading or "Subscribe", 58, bold=True)
        draw_centered_text(draw, heading or "మరిన్ని టెక్ షార్ట్స్ కోసం follow అవ్వండి", 640, font, theme.text, self.width, self.width - 220)
        body_font = pick_font(body, 38)
        draw_centered_text(draw, body, 900, body_font, theme.muted, self.width, self.width - 240)
        draw_centered_text(draw, "Telugu Tech Shorts AI", 1120, pick_font("brand", 34, bold=True), theme.accent_two, self.width)
