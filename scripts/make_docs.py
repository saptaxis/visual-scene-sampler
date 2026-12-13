"""Write the README's images to docs/.

    uv run python scripts/make_docs.py
"""

from pathlib import Path

from PIL import Image

from visual_scene_sampler.scene import Count, Obj, Spec, make_scene
from visual_scene_sampler.shapes import BACKGROUNDS, SHAPES

DOCS = Path("docs")
GAP = 8

# The README's first example.
EXAMPLE = Spec(
    count=7,
    shapes=SHAPES,
    backgrounds=("light grey",),
    objects={"a": Obj(shape="circle", colour="red"), "b": Obj(shape="star", colour="blue")},
    counts=[Count(colour="red", n=2)],
    relations=[("a", "left of", "b")],
)

# Nine scenes for the grid, left to right, top to bottom.
GRID = [
    Spec(count=1),
    Spec(count=9),
    Spec(count=6, shapes=SHAPES),
    Spec(count=5, backgrounds=("dark grey",)),
    Spec(count=7, shapes=SHAPES, backgrounds=("black",)),
    Spec(count=5, objects={"a": Obj(shape="circle", colour="red"), "b": Obj(shape="square", colour="blue")},
         relations=[("a", "above", "b")]),
    Spec(count=4, shapes=SHAPES, objects={"a": Obj(shape="star", colour="yellow")},
         relations=[("a", "in", "top right")], backgrounds=("grey",)),
    Spec(count=2, size_range=(30, 200), total_area=24000),
    Spec(count=7, counts=[Count(colour="red", n=3)], backgrounds=("light grey",)),
]


def grid(images: list[Image.Image], columns: int = 3) -> Image.Image:
    w, h = images[0].size
    rows = -(-len(images) // columns)
    # dark gaps and border, so white scenes stand apart from each other and the page
    page = Image.new("RGB", (columns * (w + GAP) + GAP, rows * (h + GAP) + GAP), (90, 90, 90))
    for i, im in enumerate(images):
        page.paste(im, (GAP + (i % columns) * (w + GAP), GAP + (i // columns) * (h + GAP)))
    return page


DOCS.mkdir(exist_ok=True)
make_scene(EXAMPLE, seed=9)[0].save(DOCS / "example.png")
grid([make_scene(spec, seed=i)[0] for i, spec in enumerate(GRID)]).save(DOCS / "grid.png")
print("wrote docs/example.png and docs/grid.png")
