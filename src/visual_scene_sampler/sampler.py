"""Many scenes: seeds per example, streams from a spec source, sets on disk, balance.

A spec source is any function from an example's index to a Spec. It is where a
task says which scenes it wants and in what proportions.
"""

import json
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
from PIL import Image

from .record import Scene
from .scene import Spec, make_scene

SpecSource = Callable[[int], Spec]


def example_seed(set_seed: int, index: int) -> int:
    """The seed for one example, from its set's seed and its index."""
    return int(np.random.SeedSequence([set_seed, index]).generate_state(1)[0])


def stream(spec_source: SpecSource, set_seed: int, n: int | None = None,
           start: int = 0) -> Iterator[tuple[int, Image.Image, Scene]]:
    """Scenes for indices start, start+1, ...; endless when n is None."""
    i = start
    while n is None or i < start + n:
        image, scene = make_scene(spec_source(i), example_seed(set_seed, i))
        scene.index = i
        yield i, image, scene
        i += 1


def write_set(out_dir: Path, spec_source: SpecSource, n: int, set_seed: int) -> Path:
    """Write n scenes as scenes/00000.png beside scenes/00000.json, plus set.json.

    One record per image: a set can be merged, split or curated by moving files.
    """
    out_dir = Path(out_dir)
    scenes = out_dir / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    for i, image, scene in stream(spec_source, set_seed, n):
        scene.image = f"{i:05d}.png"
        image.save(scenes / scene.image)
        (scenes / f"{i:05d}.json").write_text(scene.to_json())
    (out_dir / "set.json").write_text(json.dumps({"set_seed": set_seed, "n": n}, indent=2))
    return out_dir


def read_set(set_dir: Path) -> Iterator[tuple[Image.Image, Scene]]:
    """Every record in a set's scenes/ folder, in file order, with the image it names."""
    for path in sorted((Path(set_dir) / "scenes").glob("*.json")):
        scene = Scene.from_json(path.read_text())
        yield Image.open(path.parent / scene.image), scene


def balance_report(scenes: list[Scene]) -> dict[str, dict]:
    """How each field is spread across a set, so imbalance shows before anything uses it."""
    objects = [o for s in scenes for o in s.objects]
    return {
        "objects per scene": dict(sorted(Counter(len(s.objects) for s in scenes).items())),
        "background": dict(Counter(s.background for s in scenes).most_common()),
        "shape": dict(Counter(o.shape for o in objects).most_common()),
        "colour": dict(Counter(o.colour for o in objects).most_common()),
        "size (by 10 px)": dict(sorted(Counter(o.size // 10 * 10 for o in objects).items())),
    }
