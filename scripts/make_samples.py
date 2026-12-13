"""Write sample sets and contact sheets to samples/ for looking at by eye.

    uv run python scripts/make_samples.py
"""

import json
from pathlib import Path

from visual_scene_sampler.sampler import balance_report, read_set, write_set
from visual_scene_sampler.scene import SHAPES, Count, Spec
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


for name, source, n, seed in [
    ("counting", counting, 108, 0),
    ("selective-counting", selective_counting, 36, 1),
    ("all-shapes", all_shapes, 18, 2),
    ("backgrounds", backgrounds, 20, 3),
]:
    set_dir = write_set(OUT / name, source, n, set_seed=seed)
    items = list(read_set(set_dir))
    pages = write_pages(items, set_dir / "pages")
    report = balance_report([scene for _, scene in items])
    (set_dir / "balance.json").write_text(json.dumps(report, indent=2))
    print(f"{name}: {n} scenes, {len(pages)} pages in {set_dir / 'pages'}")
    for field, counts in report.items():
        print(f"  {field}: {counts}")
