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

## Reference

### The full spec

```python
from visual_scene_sampler.scene import Count, Obj, Spec, make_scene

spec = Spec(
    count=6,
    objects={"a": Obj(shape="circle", colour="red"),
             "b": Obj(shape="square", colour="blue")},
    counts=[Count(shape="circle", colour="red", n=1),    # no other red circle
            Count(shape="square", colour="blue", n=1)],  # no other blue square
    relations=[("a", "left of", "b"), ("b", "in", "bottom right")],
    shapes=("circle", "square", "triangle", "star", "cross"),
    backgrounds=("white", "grey", "black"),
)
image, record = make_scene(spec, seed=0)
```

A spec has five parts: what is allowed, the total, named objects, counts over
descriptions, and relations. Whatever it leaves open is drawn from the seed. A
spec that cannot be met raises `SpecError` saying why.

### Vocabulary

**Shapes.** Each is drawn inside a square box of `size` pixels a side around
its centre: `[x - ceil(size/2), x + floor(size/2))` across, and likewise down.

- `circle`: a disc filling the box.
- `square`: the box itself.
- `triangle`: apex at the middle of the top edge, base along the bottom edge.
- `star`: five points, one straight up, touching the top of the box; inner
  radius 0.45 of the outer.
- `cross`: a plus sign spanning the box, each arm a third of the box wide.

**Colours** (RGB): `red` (220, 40, 40), `blue` (0, 0, 255), `green`
(30, 160, 60), `yellow` (235, 200, 0), `purple` (140, 60, 180).

**Backgrounds** (grey level): `white` 255, `light grey` 215, `grey` 170,
`dark grey` 60, `black` 0. A background must be at least 100 apart in RGB
distance from every colour an object in the scene may take.

**Relations** between named objects: `left of`, `right of`, `above`, `below`.
The whole of one box lies on that side of the other, at least
`relation_margin` pixels away; nothing is required in the other direction.

**Regions**, for `(name, "in", region)`: `top left`, `top right`,
`bottom left`, `bottom right`. The box lies inside that quarter of the image,
at least `relation_margin` from the lines that divide it.

### `Spec`

| Field | Meaning | Default |
|---|---|---|
| `shapes` | shapes the generator may choose for objects it fills in | `("circle", "square", "triangle")` |
| `colours` | colours it may choose for objects it fills in | all five |
| `backgrounds` | backgrounds to choose from, one per scene | `("white",)` |
| `size_range` | least and greatest side of an object's box, in pixels, inclusive | `(40, 90)` |
| `width`, `height` | image size in pixels, the same for every scene | 448, 448 |
| `gap` | least space between any two objects' boxes, in pixels | 6 |
| `count` | exact number of objects | `None`: drawn from `count_range` |
| `count_range` | least and greatest number of objects when `count` is open | `(1, 9)` |
| `objects` | named objects, a mapping from a name to an `Obj` | empty |
| `counts` | a list of `Count`, each holding exactly | empty |
| `relations` | triples: `(a, relation, b)` between named objects, or `(a, "in", region)` | empty |
| `relation_margin` | least distance in a relation or from a region's dividing lines, in pixels | 20 |
| `total_area` | target for the pixels all objects cover together | `None` |
| `area_tolerance` | how far the total may stray from `total_area`, as a fraction | 0.05 |

### `Obj`

`Obj(shape=None, colour=None, size=None)` is one named object. Whatever is not
given is drawn like any other object's. A given shape or colour may be one the
spec's `shapes` or `colours` leave out; those limit only what the generator
chooses itself. Two named objects may look the same; relations refer to objects
by name.

### `Count`

`Count(shape=None, colour=None, n=0)` means exactly `n` objects in the scene
have every attribute given. At least one of `shape` and `colour` must be
given. Named objects count. `n=0` forbids the description.

- `Count(colour="red", n=2)`: exactly two red objects.
- `Count(shape="circle", n=1)`: exactly one circle, whatever its colour.
- `Count(shape="circle", colour="red", n=0)`: no red circles.

### How a scene is made

1. Check the spec. Unknown names, a background too close to an object colour,
   more named objects or a larger `Count` than the total allows, and relations
   that contradict each other (a loop, left to right or top to bottom) raise
   `SpecError` at once.
2. Choose each object's shape and colour: named objects first, then the
   objects the counts still need, then the total if it is open, then free
   objects that match no `Count`. No choice pushes a `Count` past its `n`.
3. Choose sizes. With `total_area`, the free sizes are scaled together and then
   adjusted a pixel at a time until the drawn total is within tolerance.
4. Place objects in order, named first, each at a random centre inside the
   image, `gap` from every other box, and keeping its relations and region.
   An object that does not fit in 200 tries starts the layout over; after 50
   layouts, `SpecError`.
5. Draw on the scene's background, and measure each object from its own mask.

### The record

| Field | Meaning |
|---|---|
| `index`, `image` | position in its set and the PNG beside the record; filled in when written to a set |
| `width`, `height`, `seed` | image size, and the seed the scene was made from |
| `spec` | the whole spec, as JSON |
| `background` | the background drawn |
| `objects` | one entry per object, in the order drawn |

Each object:

| Field | Meaning |
|---|---|
| `id` | position in the order drawn |
| `name` | its name in the spec, or `null` |
| `shape`, `colour` | from the vocabulary |
| `size` | side of its box, in pixels |
| `centre` | `[x, y]` |
| `bbox` | `[x0, y0, x1, y1]` of the drawn pixels, `x1` and `y1` exclusive |
| `area_px` | pixels drawn |

Anything else (which object is left of which, which quarter each is in, the
total area) can be computed from the record.

## License

MIT.
