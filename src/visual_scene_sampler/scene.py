"""Make a scene from a spec and a seed.

A spec pins what a scene must have. Whatever it leaves open is drawn at random
from the seed, so the same spec and seed always give the same scene.
"""

import json
from dataclasses import asdict, dataclass, field

import numpy as np
from PIL import Image

from .draw import Placement, draw
from .record import Scene
from .shapes import BACKGROUNDS, COLOURS, MIN_CONTRAST, SHAPES, contrast


class SpecError(ValueError):
    """A spec that cannot be met."""


@dataclass
class Spec:
    count: int | None = None                  # exact number of objects; None draws it from count_range
    colour_counts: dict[str, int] = field(default_factory=dict)  # exact number of these colours
    count_range: tuple[int, int] = (1, 9)
    shapes: tuple[str, ...] = ("circle", "square", "triangle")
    colours: tuple[str, ...] = tuple(COLOURS)
    backgrounds: tuple[str, ...] = ("white",)    # one is drawn per scene
    size_range: tuple[int, int] = (40, 90)    # side of each object's box, in pixels
    width: int = 448
    height: int = 448
    gap: int = 6                              # least space between two objects' boxes


PLACEMENT_TRIES = 200    # positions tried for one object before starting the scene over
SCENE_TRIES = 50         # scene layouts tried before giving up


def make_scene(spec: Spec, seed: int) -> tuple[Image.Image, Scene]:
    _check_backgrounds(spec)
    rng = np.random.default_rng(seed)
    shapes, colours = _shapes_and_colours(spec, rng)
    placements = _place(spec, shapes, colours, rng)
    background = str(rng.choice(spec.backgrounds))
    image, objects = draw(spec.width, spec.height, placements, background)
    spec_as_json = json.loads(json.dumps(asdict(spec)))   # as the record will read back from disk
    return image, Scene(spec.width, spec.height, seed, spec_as_json, objects, background=background)


def _check_backgrounds(spec: Spec) -> None:
    """Every background must stand clear of every colour an object may take."""
    for bg in spec.backgrounds:
        if bg not in BACKGROUNDS:
            raise SpecError(f"unknown background {bg!r}")
        for colour in {*spec.colours, *spec.colour_counts}:
            if contrast(BACKGROUNDS[bg], COLOURS[colour]) < MIN_CONTRAST:
                raise SpecError(f"background {bg!r} is too close to object colour {colour!r}")


def _shapes_and_colours(spec: Spec, rng) -> tuple[list[str], list[str]]:
    """Each object's shape and colour, honouring count and colour_counts."""
    for name in (*spec.shapes, *spec.colours, *spec.colour_counts):
        if name not in SHAPES and name not in COLOURS:
            raise SpecError(f"unknown shape or colour {name!r}")
    pinned = sum(spec.colour_counts.values())
    if spec.count is not None:
        count = spec.count
        if count < pinned:
            raise SpecError(f"colour_counts ask for {pinned} objects but count is {count}")
    else:
        low, high = max(spec.count_range[0], pinned), spec.count_range[1]
        if low > high:
            raise SpecError(f"colour_counts ask for {pinned} objects, above count_range {spec.count_range}")
        count = int(rng.integers(low, high + 1))

    colours = [c for c, n in spec.colour_counts.items() for _ in range(n)]
    free = [c for c in spec.colours if c not in spec.colour_counts]
    if count > pinned and not free:
        raise SpecError("colour_counts cover every colour, so the other objects have none left")
    colours += [str(rng.choice(free)) for _ in range(count - pinned)]
    rng.shuffle(colours)
    shapes = [str(rng.choice(spec.shapes)) for _ in range(count)]
    return shapes, colours


def _place(spec: Spec, shapes: list[str], colours: list[str], rng) -> list[Placement]:
    """Random sizes and non-overlapping positions; start over when an object will not fit."""
    lo, hi = spec.size_range
    for _ in range(SCENE_TRIES):
        placed: list[Placement] = []
        for shape, colour in zip(shapes, colours):
            size = int(rng.integers(lo, hi + 1))
            spot = _free_spot(spec, size, placed, rng)
            if spot is None:
                break
            placed.append(Placement(shape, colour, size, spot))
        else:
            return placed
    raise SpecError(
        f"could not place {len(shapes)} objects of size {lo}-{hi} px "
        f"in {spec.width}x{spec.height} with a {spec.gap} px gap"
    )


def _free_spot(spec: Spec, size: int, placed: list[Placement], rng) -> tuple[int, int] | None:
    h = size // 2
    for _ in range(PLACEMENT_TRIES):
        x = int(rng.integers(h + 1, spec.width - size + h))
        y = int(rng.integers(h + 1, spec.height - size + h))
        if all(_apart((x, y, size), (p.centre[0], p.centre[1], p.size), spec.gap) for p in placed):
            return (x, y)
    return None


def _apart(a, b, gap: int) -> bool:
    """True if two boxes, given as (centre x, centre y, side), are at least `gap` apart."""
    (ax, ay, asz), (bx, by, bsz) = a, b
    reach = (asz + bsz) / 2 + gap
    return abs(ax - bx) >= reach or abs(ay - by) >= reach
