# visual-scene-sampler

Synthetic visual scenes of coloured shapes, each with a full annotation. For now
that means circles, squares, triangles, stars and crosses in five colours, on
plain backgrounds.

A scene is made from a spec and a seed. Whatever the spec leaves open is
sampled from the seed, so the same spec and seed always give the same scene.

```python
from visual_scene_sampler.scene import Count, Spec, make_scene

image, record = make_scene(Spec(count=4, counts=[Count(colour="red", n=2)]), seed=3)
```

![Four shapes on white: two yellow circles, a red circle and a red triangle](docs/example.png)

```json
{
  "width": 448,
  "height": 448,
  "seed": 3,
  "spec": {"count": 4, "count_range": [1, 9], "objects": {}, "counts": [{"shape": null, "colour": "red", "n": 2}], "relations": [], "relation_margin": 20, "shapes": ["circle", "square", "triangle"], "colours": ["red", "blue", "green", "yellow", "purple"], "backgrounds": ["white"], "size_range": [40, 90], "width": 448, "height": 448, "gap": 6, "total_area": null, "area_tolerance": 0.05},
  "background": "white",
  "objects": [
    {"id": 0, "shape": "circle", "colour": "yellow", "size": 42, "centre": [273, 215], "bbox": [252, 194, 294, 236], "area_px": 1380, "name": null},
    {"id": 1, "shape": "circle", "colour": "red", "size": 44, "centre": [129, 86], "bbox": [107, 64, 151, 108], "area_px": 1516, "name": null},
    {"id": 2, "shape": "triangle", "colour": "red", "size": 56, "centre": [299, 316], "bbox": [271, 288, 327, 344], "area_px": 1596, "name": null},
    {"id": 3, "shape": "circle", "colour": "yellow", "size": 62, "centre": [43, 74], "bbox": [12, 43, 74, 105], "area_px": 3000, "name": null}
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
