"""Look at scenes by eye: each image beside its record, many to a page."""

import json
import textwrap
from dataclasses import asdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .record import Scene
from .scene import Spec

TEXT_WIDTH = 800
FONT_SIZE = 24
LABEL_SIZE = 16


def _font(size: int = FONT_SIZE) -> ImageFont.ImageFont:
    for path in ("/System/Library/Fonts/Menlo.ttc", "DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def _pinned(spec: dict) -> dict:
    """The spec fields that differ from the defaults, which are what the scene asked for."""
    defaults = json.loads(json.dumps(asdict(Spec())))
    spec = json.loads(json.dumps(spec))
    return {k: _drop_none(v) for k, v in spec.items() if defaults.get(k) != v}


def _drop_none(value):
    """Leave out what a named object or count did not pin."""
    if isinstance(value, dict):
        return {k: _drop_none(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_drop_none(v) for v in value]
    return value


def panel(image: Image.Image, scene: Scene) -> Image.Image:
    """The image with object names, or ids, drawn on it, and the record as text to its right.

    The panel is as tall as the image, or as the text if that is longer.
    """
    font = _font()
    label_font = _font(LABEL_SIZE)
    labelled = image.copy()
    d = ImageDraw.Draw(labelled)
    for o in scene.objects:
        d.text(o.centre, o.name or str(o.id), font=label_font, fill="black", anchor="mm",
               stroke_width=3, stroke_fill="white")
    d.rectangle([0, 0, image.width - 1, image.height - 1], outline="grey")

    pinned = _pinned(scene.spec)
    spec = textwrap.wrap(f"spec {json.dumps(pinned) if pinned else 'defaults'}", 50, subsequent_indent="     ")
    lines = [f"seed {scene.seed}   {len(scene.objects)} objects   {scene.background}", *spec, ""]
    lines.append("id name colour  shape     size  centre      area")
    for o in scene.objects:
        lines.append(f"{o.id:>2} {o.name or '':<4} {o.colour:<7} {o.shape:<9} {o.size:>4}  "
                     f"({o.centre[0]:>3},{o.centre[1]:>3})  {o.area_px:>5}")
    text = "\n".join(lines)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    text_height = probe.multiline_textbbox((0, 0), text, font=font, spacing=6)[3] + 24

    out = Image.new("RGB", (image.width + TEXT_WIDTH, max(image.height, text_height)), "white")
    out.paste(labelled, (0, 0))
    ImageDraw.Draw(out).multiline_text((image.width + 16, 12), text, font=font, fill="black", spacing=6)
    return out


def grid(panels: list[Image.Image], columns: int = 2) -> Image.Image:
    """Panels in rows, left to right, `columns` to a row; each row as tall as its tallest panel."""
    width = max(p.width for p in panels)
    rows = [panels[i:i + columns] for i in range(0, len(panels), columns)]
    heights = [max(p.height for p in row) for row in rows]
    page = Image.new("RGB", (columns * width, sum(heights)), "white")
    y = 0
    for row, height in zip(rows, heights):
        for j, p in enumerate(row):
            page.paste(p, (j * width, y))
        y += height
    return page


def write_pages(items: list[tuple[Image.Image, Scene]], out_dir: Path,
                per_page: int = 5, columns: int = 1) -> list[Path]:
    """Write contact sheets of panels, `per_page` to a page. Returns the page paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for start in range(0, len(items), per_page):
        page = grid([panel(im, sc) for im, sc in items[start:start + per_page]], columns)
        path = out_dir / f"page-{start // per_page + 1:03d}.png"
        page.save(path)
        paths.append(path)
    return paths
