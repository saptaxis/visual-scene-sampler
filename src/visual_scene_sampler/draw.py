"""Draw objects onto a canvas, and measure what each one covers."""

from dataclasses import dataclass
from functools import cache

import numpy as np
from PIL import Image, ImageDraw

from .record import Object
from .shapes import BACKGROUNDS, COLOURS, shape_outline


@dataclass
class Placement:
    shape: str
    colour: str
    size: int
    centre: tuple[int, int]
    name: str | None = None


def _draw_shape(canvas: ImageDraw.ImageDraw, p: Placement, fill) -> None:
    if p.shape == "circle":
        cx, cy = p.centre
        h = p.size / 2
        canvas.ellipse([cx - h, cy - h, cx + h - 1, cy + h - 1], fill=fill)
    else:
        # PIL fills a polygon's boundary pixels too, so draw the outline one pixel
        # smaller, as for the circle: the shape covers [x - size/2, x + size/2).
        cx, cy = p.centre
        canvas.polygon(shape_outline(p.shape, (cx - 0.5, cy - 0.5), p.size - 1), fill=fill)


def draw(width: int, height: int, placements: list[Placement],
         background: str = "white") -> tuple[Image.Image, list[Object]]:
    """Draw the placements in order. Returns the image and one record per object.

    Each object's area and bounding box come from its own mask, so they are what was
    actually drawn.
    """
    image = Image.new("RGB", (width, height), BACKGROUNDS[background])
    canvas = ImageDraw.Draw(image)
    objects = []
    for i, p in enumerate(placements):
        mask = Image.new("L", (width, height), 0)
        _draw_shape(ImageDraw.Draw(mask), p, fill=255)
        _draw_shape(canvas, p, fill=COLOURS[p.colour])
        m = np.asarray(mask)
        ys, xs = np.nonzero(m)
        objects.append(Object(
            id=i,
            shape=p.shape,
            colour=p.colour,
            size=p.size,
            centre=p.centre,
            bbox=(int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1),
            area_px=len(xs),
            name=p.name,
        ))
    return image, objects


@cache
def drawn_area(shape: str, size: int) -> int:
    """Pixels a shape of this size covers when drawn; the same wherever it is placed."""
    _, (obj,) = draw(size + 2, size + 2, [Placement(shape, "red", size, (size // 2 + 1, size // 2 + 1))])
    return obj.area_px
