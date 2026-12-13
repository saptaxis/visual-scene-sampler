# visual-scene-sampler

Synthetic visual scenes, each with a full annotation.

Every image comes with a JSON record of what is in it: each object's shape,
colour, size, position, bounding box and area as drawn. Scenes are made to a
specification ("seven shapes, four of them red"), and whatever the specification leaves open is sampled from a seed, so
any scene can be regenerated exactly. A sampler core turns this into balanced,
reproducible image sets, or into an endless stream for a search or a training
loop.

It knows nothing about questions or models. Images come out as Pillow images and PNGs,
records as JSON; turning them into questions, answers and model inputs is left
to the code that uses them.

Shapes for now. Other kinds of scene may follow.

**Status:** early research code. Specs can pin counts and colour counts so far.

## Use

```python
from visual_scene_sampler.scene import Spec, make_scene
from visual_scene_sampler.sampler import write_set

image, record = make_scene(Spec(count=5, colour_counts={"red": 2}), seed=0)
write_set("sets/counting", lambda i: Spec(count=1 + i % 9), n=900, set_seed=0)
```

`uv run python scripts/make_samples.py` writes sample sets and contact sheets
(each image beside its record) to `samples/`. `uv run pytest` runs the tests.
