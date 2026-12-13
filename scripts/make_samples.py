"""Write sample sets and contact sheets to samples/ for looking at by eye.

    uv run python scripts/make_samples.py
"""

import json
from pathlib import Path

from visual_scene_sampler.sampler import balance_report, read_set, write_set
from visual_scene_sampler.scene import SHAPES, Count, Obj, Spec
from visual_scene_sampler.shapes import BACKGROUNDS
from visual_scene_sampler.view import write_pages

OUT = Path("samples")


def counting(i: int) -> Spec:
    """Counts 1-9 in turn, the three starting shapes."""
    return Spec(count=1 + i % 9)


def selective_counting(i: int) -> Spec:
    """Counts 1-9 in turn, with 0-3 red objects among them, independent of the total."""
    total = 1 + i % 9
    return Spec(count=total, counts=[Count(colour="red", n=min(i // 9 % 4, total))])


def all_shapes(i: int) -> Spec:
    """All five shapes, including the two held back for testing."""
    return Spec(count=1 + i % 9, shapes=SHAPES)


def backgrounds(i: int) -> Spec:
    """Counts 1-9 on every background."""
    return Spec(count=1 + i % 9, backgrounds=tuple(BACKGROUNDS))


def relations(i: int) -> Spec:
    """A red circle and a blue square in each of the four relations, among other objects,
    with no other red circle or blue square."""
    relation = ["left of", "right of", "above", "below"][i % 4]
    return Spec(count=2 + i % 5,
                objects={"a": Obj(shape="circle", colour="red"), "b": Obj(shape="square", colour="blue")},
                counts=[Count(shape="circle", colour="red", n=1), Count(shape="square", colour="blue", n=1)],
                relations=[("a", relation, "b")])


def regions(i: int) -> Spec:
    """One named triangle in each quarter in turn."""
    region = ["top left", "top right", "bottom left", "bottom right"][i % 4]
    return Spec(count=1 + i % 6, objects={"a": Obj(shape="triangle")}, relations=[("a", "in", region)])


def matched_area(i: int) -> Spec:
    """Counts 1-9 with the same total area, about 12,000 pixels."""
    return Spec(count=1 + i % 9, size_range=(30, 160), total_area=12000)


for name, source, n, seed in [
    ("counting", counting, 108, 0),
    ("selective-counting", selective_counting, 36, 1),
    ("all-shapes", all_shapes, 18, 2),
    ("backgrounds", backgrounds, 20, 3),
    ("relations", relations, 20, 4),
    ("regions", regions, 20, 5),
    ("matched-area", matched_area, 18, 6),
]:
    set_dir = write_set(OUT / name, source, n, set_seed=seed)
    items = list(read_set(set_dir))
    pages = write_pages(items, set_dir / "pages")
    report = balance_report([scene for _, scene in items])
    (set_dir / "balance.json").write_text(json.dumps(report, indent=2))
    print(f"{name}: {n} scenes, {len(pages)} pages in {set_dir / 'pages'}")
    for field, counts in report.items():
        print(f"  {field}: {counts}")
