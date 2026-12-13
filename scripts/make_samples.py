"""Write sample sets and contact sheets to samples/ for looking at by eye.

    uv run python scripts/make_samples.py

samples/features/ has a few scenes for each part of the spec, to check that part
alone. samples/all/ has many scenes that mix every part, every shape, colour and
background.
"""

import json
from pathlib import Path

import numpy as np

from visual_scene_sampler.sampler import balance_report, read_set, write_set
from visual_scene_sampler.scene import RELATIONS, REGIONS, Count, Obj, Spec
from visual_scene_sampler.shapes import BACKGROUNDS, COLOURS, SHAPES

OUT = Path("samples")
EVERYTHING = dict(shapes=SHAPES, colours=tuple(COLOURS), backgrounds=tuple(BACKGROUNDS))
RED_CIRCLE, BLUE_SQUARE = Obj(shape="circle", colour="red"), Obj(shape="square", colour="blue")


def cycle(i, options):
    return options[i % len(options)]


# One spec source per part of the spec. Each takes the index in the set.
FEATURES = {
    "count": lambda i: Spec(count=1 + i % 9),
    "count-range": lambda i: Spec(count_range=(3, 6)),
    "all-shapes": lambda i: Spec(count=1 + i % 9, shapes=SHAPES),
    "backgrounds": lambda i: Spec(count=1 + i % 9, backgrounds=tuple(BACKGROUNDS)),
    "count-a-colour": lambda i: Spec(count=6, counts=[Count(colour="red", n=i % 4)]),
    "count-a-shape": lambda i: Spec(count=6, counts=[Count(shape="circle", n=i % 4)]),
    "count-a-shape-and-colour": lambda i: Spec(count=6, counts=[Count(shape="square", colour="blue", n=i % 3)]),
    "count-zero": lambda i: Spec(count=8, colours=("red", "blue"), counts=[Count(shape="circle", colour="red", n=0)]),
    "exactly-one-circle": lambda i: Spec(count=1 + i % 9, counts=[Count(shape="circle", n=1)]),
    "named-objects": lambda i: Spec(count=4, objects={"a": Obj(shape="star", colour="green", size=80)}),
    "named-look-alikes": lambda i: Spec(count=5, objects={"a": BLUE_SQUARE, "b": BLUE_SQUARE}),
    "relations": lambda i: Spec(count=2 + i % 5, objects={"a": RED_CIRCLE, "b": BLUE_SQUARE},
                                relations=[("a", cycle(i, list(RELATIONS)), "b")]),
    "relation-chain": lambda i: Spec(count=5, objects={"a": Obj(colour="red"), "b": Obj(colour="blue"), "c": Obj(colour="green")},
                                     relations=[("a", "left of", "b"), ("b", "above", "c")]),
    "regions": lambda i: Spec(count=1 + i % 6, objects={"a": Obj(shape="triangle")},
                              relations=[("a", "in", cycle(i, list(REGIONS)))]),
    "region-and-relation": lambda i: Spec(count=4, objects={"a": RED_CIRCLE, "b": BLUE_SQUARE},
                                          relations=[("a", "in", cycle(i, list(REGIONS))), ("b", "below", "a")]),
    "binding-no-scene": lambda i: Spec(count=5, counts=[Count(shape="circle", colour="red", n=0), Count(shape="square", colour="blue", n=0),
                                                        Count(shape="circle", colour="blue", n=1), Count(shape="square", colour="red", n=1)]),
    "matched-area": lambda i: Spec(count=1 + i % 9, size_range=(30, 160), total_area=12000),
}


def everything(i: int) -> Spec:
    """A random mix of every part of the spec, on every shape, colour and background."""
    rng = np.random.default_rng(i)
    pick = lambda options: options[rng.integers(len(options))]
    count = int(rng.integers(1, 10))
    spec = dict(count=count, **EVERYTHING)
    kind = pick(["plain", "counts", "named", "relation", "region", "area"])
    if kind == "counts":
        spec["counts"] = [Count(colour=pick(list(COLOURS)), n=int(rng.integers(0, count + 1)))]
    if kind in ("named", "relation", "region") and count >= 2:
        spec["objects"] = {"a": Obj(shape=pick(SHAPES), colour=pick(list(COLOURS))),
                           "b": Obj(shape=pick(SHAPES), colour=pick(list(COLOURS)))}
        if kind == "relation":
            spec["relations"] = [("a", pick(list(RELATIONS)), "b")]
        if kind == "region":
            spec["relations"] = [("a", "in", pick(list(REGIONS)))]
    if kind == "area":
        spec.update(size_range=(30, 200), total_area=12000)   # a lone star needs about 190 px
    return Spec(**spec)


def write(name: str, source, n: int, seed: int) -> None:
    from visual_scene_sampler.view import write_pages
    set_dir = write_set(OUT / name, source, n, set_seed=seed)
    items = list(read_set(set_dir))
    write_pages(items, set_dir / "pages")
    (set_dir / "balance.json").write_text(json.dumps(balance_report([s for _, s in items]), indent=2))
    print(f"{name}: {n} scenes")


for seed, (name, source) in enumerate(FEATURES.items()):
    write(f"features/{name}", source, 10, seed)
write("all", everything, 300, 1000)
