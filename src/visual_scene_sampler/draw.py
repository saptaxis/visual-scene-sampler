"""Draw objects onto a canvas, and measure what each one covers."""

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from .record import Object
from .shapes import COLOURS, shape_outline

BACKGROUND = (255, 255, 255)


@dataclass
class Placement:
    shape: str
    colour: str
    size: int
    centre: tuple[int, int]


def _draw_shape(canvas: ImageDraw.ImageDraw, p: Placement, fill) -> None:
    if p.shape == "circle":
        cx, cy = p.centre
        h = p.size / 2
        canvas.ellipse([cx - h, cy - h, cx + h - 1, cy + h - 1], fill=fill)
    else:
        canvas.polygon(shape_outline(p.shape, p.centre, p.size), fill=fill)


def draw(width: int, height: int, placements: list[Placement]) -> tuple[Image.Image, list[Object]]:
    """Draw the placements in order. Returns the image and one record per object.

    Each object's area is counted from its own mask, so it is what was actually drawn.
    """
    image = Image.new("RGB", (width, height), BACKGROUND)
    canvas = ImageDraw.Draw(image)
    objects = []
    for i, p in enumerate(placements):
        mask = Image.new("L", (width, height), 0)
        _draw_shape(ImageDraw.Draw(mask), p, fill=255)
        _draw_shape(canvas, p, fill=COLOURS[p.colour])
        cx, cy = p.centre
        h = p.size // 2
        objects.append(Object(
            id=i,
            shape=p.shape,
            colour=p.colour,
            size=p.size,
            centre=(cx, cy),
            bbox=(cx - h, cy - h, cx - h + p.size, cy - h + p.size),
            area_px=int(np.count_nonzero(np.asarray(mask))),
        ))
    return image, objects
