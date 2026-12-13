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
class Count:
    """Exactly `n` objects in the scene match this description."""
    shape: str | None = None
    colour: str | None = None
    n: int = 0

    def matches(self, shape: str, colour: str) -> bool:
        return (self.shape in (None, shape)) and (self.colour in (None, colour))


@dataclass
class Obj:
    """A named object. What is not pinned is drawn like any other object's."""
    shape: str | None = None
    colour: str | None = None
    size: int | None = None


@dataclass
class Spec:
    count: int | None = None                  # exact number of objects; None draws it from count_range
    count_range: tuple[int, int] = (1, 9)
    objects: dict[str, Obj] = field(default_factory=dict)   # named objects, by name
    counts: list[Count] = field(default_factory=list)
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
    slots = _slots(spec, rng)
    placements = _place(spec, slots, rng)
    background = str(rng.choice(spec.backgrounds))
    image, objects = draw(spec.width, spec.height, placements, background)
    spec_as_json = json.loads(json.dumps(asdict(spec)))   # as the record will read back from disk
    return image, Scene(spec.width, spec.height, seed, spec_as_json, objects, background=background)


@dataclass
class Slot:
    """One object before it is placed: its name if any, shape, colour, and pinned size if any."""
    name: str | None
    shape: str
    colour: str
    size: int | None = None


def _check_backgrounds(spec: Spec) -> None:
    """Every background must stand clear of every colour an object may take."""
    for bg in spec.backgrounds:
        if bg not in BACKGROUNDS:
            raise SpecError(f"unknown background {bg!r}")
        pinned = [c.colour for c in spec.counts if c.n > 0] + [o.colour for o in spec.objects.values()]
        for colour in {*spec.colours, *filter(None, pinned)}:
            if contrast(BACKGROUNDS[bg], COLOURS[colour]) < MIN_CONTRAST:
                raise SpecError(f"background {bg!r} is too close to object colour {colour!r}")


def _slots(spec: Spec, rng) -> list[Slot]:
    """Every object's shape and colour, named objects first, so that every count holds exactly."""
    _check_names(spec)
    for _ in range(SCENE_TRIES):
        slots = _try_slots(spec, rng)
        if slots is not None:
            return slots
    raise SpecError("the named objects and counts cannot all hold at once")


def _try_slots(spec: Spec, rng) -> list[Slot] | None:
    """One try: named objects, then the objects the counts still need, then free objects
    up to the total.

    Returns None when this try's random choices leave the counts unmet.
    """
    slots: list[Slot] = []
    for name, obj in spec.objects.items():
        pair = _choose(spec, slots, obj.shape, obj.colour, rng)
        if pair is None:
            return None
        slots.append(Slot(name, *pair, size=obj.size))
    named = len(slots)

    for count in spec.counts:
        while _matching(slots, count) < count.n:
            pair = _choose(spec, slots, count.shape, count.colour, rng)
            if pair is None:
                return None
            slots.append(Slot(None, *pair))

    low, high = spec.count_range
    total = spec.count if spec.count is not None else int(rng.integers(max(low, len(slots)), high + 1))
    if len(slots) > total:
        return None
    # the rest may match no count, since every count is already met
    free = [(s, c) for s in spec.shapes for c in spec.colours
            if not any(count.matches(s, c) for count in spec.counts)]
    if len(slots) < total and not free:
        raise SpecError("the counts leave no shape and colour for the other objects")
    slots += [Slot(None, *free[rng.integers(len(free))]) for _ in range(total - len(slots))]
    unnamed = slots[named:]
    rng.shuffle(unnamed)
    return slots[:named] + unnamed


def _choose(spec: Spec, slots: list[Slot], shape: str | None, colour: str | None, rng):
    """A shape and colour with any given ones kept, that pushes no count past its n; or None."""
    shapes = (shape,) if shape else spec.shapes
    colours = (colour,) if colour else spec.colours
    choices = [(s, c) for s in shapes for c in colours
               if all(_matching(slots, count) < count.n for count in spec.counts if count.matches(s, c))]
    return choices[rng.integers(len(choices))] if choices else None


def _matching(slots: list[Slot], count: Count) -> int:
    return sum(count.matches(s.shape, s.colour) for s in slots)


def _check_names(spec: Spec) -> None:
    """Names a spec uses must be drawable, and counts must fit the total."""
    for shape in spec.shapes:
        if shape not in SHAPES:
            raise SpecError(f"unknown shape {shape!r}")
    for colour in spec.colours:
        if colour not in COLOURS:
            raise SpecError(f"unknown colour {colour!r}")
    for name, obj in spec.objects.items():
        if obj.shape not in (None, *SHAPES) or obj.colour not in (None, *COLOURS):
            raise SpecError(f"unknown shape or colour for {name!r}: {obj}")
    for count in spec.counts:
        if count.shape is None and count.colour is None:
            raise SpecError("a Count needs a shape or a colour")
        if count.shape not in (None, *SHAPES) or count.colour not in (None, *COLOURS):
            raise SpecError(f"unknown shape or colour in {count}")
        if count.n < 0:
            raise SpecError(f"a Count cannot be negative: {count}")
    need = max([len(spec.objects)] + [c.n for c in spec.counts])
    if spec.count is not None and need > spec.count:
        raise SpecError(f"named objects and counts ask for at least {need} objects, but count is {spec.count}")
    if need > spec.count_range[1]:
        raise SpecError(f"named objects and counts ask for at least {need} objects, above count_range {spec.count_range}")


def _place(spec: Spec, slots: list[Slot], rng) -> list[Placement]:
    """Sizes and non-overlapping positions; start over when an object will not fit."""
    lo, hi = spec.size_range
    for _ in range(SCENE_TRIES):
        placed: list[Placement] = []
        for slot in slots:
            size = slot.size or int(rng.integers(lo, hi + 1))
            spot = _free_spot(spec, size, placed, rng)
            if spot is None:
                break
            placed.append(Placement(slot.shape, slot.colour, size, spot, slot.name))
        else:
            return placed
    raise SpecError(
        f"could not place {len(slots)} objects of size {lo}-{hi} px "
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
