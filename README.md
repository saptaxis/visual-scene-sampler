# visual-scene-sampler

Synthetic visual scenes of coloured shapes, each with a full annotation. For now
that means circles, squares, triangles, stars and crosses in five colours, on
plain backgrounds.

A scene is made from a spec and a seed. Whatever the spec leaves open is
sampled from the seed, so the same spec and seed always give the same scene.

```python
from visual_scene_sampler.scene import Spec, make_scene

image, record = make_scene(Spec(count=4, colour_counts={"red": 2}), seed=3)
```

<img src="docs/example.png" width="320" alt="Four shapes on white: a blue square, a purple triangle, a red triangle and a red circle">

```json
{
  "width": 448,
  "height": 448,
  "seed": 3,
  "spec": {"count": 4, "colour_counts": {"red": 2}, "count_range": [1, 9], "shapes": ["circle", "square", "triangle"], "colours": ["red", "blue", "green", "yellow", "purple"], "backgrounds": ["white"], "size_range": [40, 90], "width": 448, "height": 448, "gap": 6},
  "background": "white",
  "objects": [
    {"id": 0, "shape": "triangle", "colour": "purple", "size": 44, "centre": [156, 197], "bbox": [134, 175, 179, 220], "area_px": 1013},
    {"id": 1, "shape": "triangle", "colour": "red", "size": 71, "centre": [96, 295], "bbox": [60, 259, 132, 331], "area_px": 2628},
    {"id": 2, "shape": "square", "colour": "blue", "size": 77, "centre": [51, 81], "bbox": [12, 42, 90, 120], "area_px": 6084},
    {"id": 3, "shape": "circle", "colour": "red", "size": 63, "centre": [182, 372], "bbox": [150, 340, 213, 403], "area_px": 3117}
  ]
}
```

**Status:** early research code; it will keep changing.

## Use

Sets of scenes, balanced by a function from index to spec:

```python
from visual_scene_sampler.sampler import read_set, write_set
from visual_scene_sampler.scene import Spec

write_set("sets/counting", lambda i: Spec(count=1 + i % 9), n=900, set_seed=0)
for image, record in read_set("sets/counting"):
    ...
```

A set on disk is one PNG and one JSON per scene, side by side, plus the set's
seed:

```
sets/counting/
  set.json
  scenes/00000.png
  scenes/00000.json
  ...
```

`uv run python scripts/make_samples.py` writes sample sets with contact sheets
(each image beside its record) to `samples/`. `uv run pytest` runs the tests.

## License

MIT.
