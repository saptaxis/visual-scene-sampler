"""Make a scene from a spec and a seed.

A spec pins what a scene must have. Whatever it leaves open is drawn at random
from the seed, so the same spec and seed always give the same scene.
"""

import json
import math
from dataclasses import asdict, dataclass, field

import numpy as np
from PIL import Image

from .draw import Placement, draw, drawn_area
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
    relations: list[tuple[str, str, str]] = field(default_factory=list)   # (name, relation, name or region)
    relation_margin: int = 20                 # least distance between two boxes, or a box and a region's edge
    shapes: tuple[str, ...] = ("circle", "square", "triangle")
    colours: tuple[str, ...] = tuple(COLOURS)
    backgrounds: tuple[str, ...] = ("white",)    # one is drawn per scene
    size_range: tuple[int, int] = (40, 90)    # side of each object's box, in pixels
    width: int = 448
    height: int = 448
    gap: int = 6                              # least space between two objects' boxes
    total_area: int | None = None             # target for the pixels all objects cover together
    area_tolerance: float = 0.05              # how far the total may stray, as a fraction


# A relation between two named objects, judged on their boxes (x0, y0, x1, y1):
# true when the whole of a's box lies on that side of b's, at least m pixels away.
RELATIONS = {
    "left of": lambda a, b, m: a[2] + m <= b[0],
    "right of": lambda a, b, m: b[2] + m <= a[0],
    "above": lambda a, b, m: a[3] + m <= b[1],
    "below": lambda a, b, m: b[3] + m <= a[1],
}

# A region of the image, for (name, "in", region): true when the whole box (x0, y0, x1, y1)
# lies inside that quarter of a w x h image, at least m pixels from the lines dividing it.
REGIONS = {
    "top left": lambda box, w, h, m: box[2] + m <= w / 2 and box[3] + m <= h / 2,
    "top right": lambda box, w, h, m: box[0] - m >= w / 2 and box[3] + m <= h / 2,
    "bottom left": lambda box, w, h, m: box[2] + m <= w / 2 and box[1] - m >= h / 2,
    "bottom right": lambda box, w, h, m: box[0] - m >= w / 2 and box[1] - m >= h / 2,
}

AREA_NUDGES = 1000       # one-pixel size changes tried to bring the total area within tolerance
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
    _check_relations(spec)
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


def _check_relations(spec: Spec) -> None:
    """Relations must name named objects and known regions, and must not contradict each other.

    A contradiction is a loop in left-to-right or top-to-bottom order: a left of b,
    b left of c, c left of a.
    """
    order = {"left of": ("x", False), "right of": ("x", True), "above": ("y", False), "below": ("y", True)}
    edges = {"x": set(), "y": set()}
    for a, relation, b in spec.relations:
        if relation == "in":
            if a not in spec.objects:
                raise SpecError(f"{a!r} in a relation is not a named object")
            if b not in REGIONS:
                raise SpecError(f"unknown region {b!r}")
            continue
        if relation not in RELATIONS:
            raise SpecError(f"unknown relation {relation!r}")
        for name in (a, b):
            if name not in spec.objects:
                raise SpecError(f"{name!r} in a relation is not a named object")
        axis, flipped = order[relation]
        edges[axis].add((b, a) if flipped else (a, b))
    for axis, pairs in edges.items():
        if _has_loop(pairs):
            raise SpecError(f"the relations contradict each other: {spec.relations}")


def _has_loop(pairs: set[tuple[str, str]]) -> bool:
    """True if following the pairs (a before b) can lead back to where it started."""
    after = {}
    for a, b in pairs:
        after.setdefault(a, set()).add(b)
    def reaches(start, target, seen):
        for nxt in after.get(start, ()):
            if nxt == target or (nxt not in seen and reaches(nxt, target, seen | {nxt})):
                return True
        return False
    return any(reaches(a, a, {a}) for a in after)


def _place(spec: Spec, slots: list[Slot], rng) -> list[Placement]:
    """Sizes and non-overlapping positions, relations kept; start over when an object will not fit."""
    lo, hi = spec.size_range
    for _ in range(SCENE_TRIES):
        placed: list[Placement] = []
        for slot, size in zip(slots, _sizes(spec, slots, rng)):
            spot = _free_spot(spec, slot.name, size, placed, rng)
            if spot is None:
                break
            placed.append(Placement(slot.shape, slot.colour, size, spot, slot.name))
        else:
            return placed
    asked = " and the relations asked for" if spec.relations else ""
    raise SpecError(
        f"could not place {len(slots)} objects of size {lo}-{hi} px "
        f"in {spec.width}x{spec.height} with a {spec.gap} px gap{asked}"
    )


def _sizes(spec: Spec, slots: list[Slot], rng) -> list[int]:
    """Each object's size: pinned, or drawn from size_range, then fitted to total_area if set."""
    lo, hi = spec.size_range
    sizes = [slot.size or int(rng.integers(lo, hi + 1)) for slot in slots]
    if spec.total_area is None:
        return sizes
    free = [i for i, slot in enumerate(slots) if slot.size is None]

    def area(indices):
        return sum(drawn_area(slots[i].shape, sizes[i]) for i in indices)

    # scale the free sizes together, so they keep their spread
    fixed = area(i for i in range(len(slots)) if i not in free)
    if free:
        k = math.sqrt(max(spec.total_area - fixed, 0) / area(free))
        for i in free:
            sizes[i] = min(max(round(sizes[i] * k), lo), hi)
    # then a pixel at a time, a random free object each step, until within tolerance
    for _ in range(AREA_NUDGES):
        total = area(range(len(slots)))
        if abs(total - spec.total_area) <= spec.area_tolerance * spec.total_area:
            return sizes
        step = 1 if total < spec.total_area else -1
        movable = [i for i in free if lo <= sizes[i] + step <= hi]
        if not movable:
            break
        sizes[movable[rng.integers(len(movable))]] += step
    raise SpecError(f"total_area {spec.total_area} cannot be met by {len(slots)} objects "
                    f"with sizes in {spec.size_range}")


def _free_spot(spec: Spec, name: str | None, size: int, placed: list[Placement],
               rng) -> tuple[int, int] | None:
    """A random centre where the object is clear of the others and keeps its relations."""
    for _ in range(PLACEMENT_TRIES):
        # any centre whose box stays inside the image
        x = int(rng.integers((size + 1) // 2, spec.width - size // 2 + 1))
        y = int(rng.integers((size + 1) // 2, spec.height - size // 2 + 1))
        box = _box((x, y), size)
        if not all(_apart(box, _box(p.centre, p.size), spec.gap) for p in placed):
            continue
        if _relations_hold(spec, name, box, placed):
            return (x, y)
    return None


def _relations_hold(spec: Spec, name: str | None, box, placed: list[Placement]) -> bool:
    """This object's region holds, and every relation between it and one already placed."""
    boxes = {p.name: _box(p.centre, p.size) for p in placed if p.name}
    for a, relation, b in spec.relations:
        if relation == "in":
            if a == name and not REGIONS[b](box, spec.width, spec.height, spec.relation_margin):
                return False
            continue
        holds = RELATIONS[relation]
        if a == name and b in boxes and not holds(box, boxes[b], spec.relation_margin):
            return False
        if b == name and a in boxes and not holds(boxes[a], box, spec.relation_margin):
            return False
    return True


def _box(centre: tuple[int, int], size: int) -> tuple[int, int, int, int]:
    """The pixels an object is drawn inside: (x0, y0, x1, y1), x1 and y1 exclusive."""
    x, y = centre
    return (x - (size + 1) // 2, y - (size + 1) // 2, x + size // 2, y + size // 2)


def _apart(a, b, gap: int) -> bool:
    """True if two boxes are at least `gap` apart, side to side or top to bottom."""
    return (a[2] + gap <= b[0] or b[2] + gap <= a[0] or
            a[3] + gap <= b[1] or b[3] + gap <= a[1])
