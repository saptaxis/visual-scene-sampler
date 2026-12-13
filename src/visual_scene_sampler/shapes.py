"""The shapes, colours and backgrounds a scene can use.

Every shape fits a square box of side `size` centred on its centre.
Adding a shape is one entry in SHAPES plus a branch in shape_outline.
"""

import math

COLOURS = {
    "red": (220, 40, 40),
    "blue": (0, 0, 255),
    "green": (30, 160, 60),
    "yellow": (235, 200, 0),
    "purple": (140, 60, 180),
}

BACKGROUNDS = {
    "white": (255, 255, 255),
    "light grey": (215, 215, 215),
    "grey": (170, 170, 170),
    "dark grey": (60, 60, 60),
    "black": (0, 0, 0),
}

MIN_CONTRAST = 100   # least RGB distance between a background and any object colour


def contrast(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


SHAPES = ("circle", "square", "triangle", "star", "cross")

Point = tuple[float, float]


def shape_outline(shape: str, centre: Point, size: int) -> list[Point]:
    """The polygon for a shape. The circle is drawn as an ellipse and has no outline."""
    cx, cy = centre
    h = size / 2
    if shape == "square":
        return [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    if shape == "triangle":
        return [(cx, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    if shape == "star":
        # Five points; the inner radius is 0.45 of the outer.
        points = []
        for k in range(10):
            r = h if k % 2 == 0 else 0.45 * h
            a = -math.pi / 2 + k * math.pi / 5
            points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return points
    if shape == "cross":
        # A plus sign whose arms are a third of the box wide.
        t = size / 6
        return [
            (cx - t, cy - h), (cx + t, cy - h), (cx + t, cy - t), (cx + h, cy - t),
            (cx + h, cy + t), (cx + t, cy + t), (cx + t, cy + h), (cx - t, cy + h),
            (cx - t, cy + t), (cx - h, cy + t), (cx - h, cy - t), (cx - t, cy - t),
        ]
    raise ValueError(f"no outline for shape {shape!r}")


def polygon_area(points: list[Point]) -> float:
    """Shoelace formula."""
    total = 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        total += x0 * y1 - x1 * y0
    return abs(total) / 2
