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
    """Write n scenes: images/00000.png ..., records.jsonl (each naming its image), set.json."""
    out_dir = Path(out_dir)
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    with open(out_dir / "records.jsonl", "w") as records:
        for i, image, scene in stream(spec_source, set_seed, n):
            scene.image = f"images/{i:05d}.png"
            image.save(out_dir / scene.image)
            records.write(scene.to_json() + "\n")
    (out_dir / "set.json").write_text(json.dumps({"set_seed": set_seed, "n": n}, indent=2))
    return out_dir


def read_set(set_dir: Path) -> Iterator[tuple[Image.Image, Scene]]:
    """Each record with the image it names, so lines can be filtered or reordered safely."""
    set_dir = Path(set_dir)
    with open(set_dir / "records.jsonl") as records:
        for line in records:
            scene = Scene.from_json(line)
            yield Image.open(set_dir / scene.image), scene


def balance_report(scenes: list[Scene]) -> dict[str, dict]:
    """How each field is spread across a set, so imbalance shows before anything uses it."""
    objects = [o for s in scenes for o in s.objects]
    return {
        "objects per scene": dict(sorted(Counter(len(s.objects) for s in scenes).items())),
        "shape": dict(Counter(o.shape for o in objects).most_common()),
        "colour": dict(Counter(o.colour for o in objects).most_common()),
        "size (by 10 px)": dict(sorted(Counter(o.size // 10 * 10 for o in objects).items())),
    }
