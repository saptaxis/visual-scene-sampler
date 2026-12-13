"""The record of a scene: every object in it, as drawn."""

import json
from dataclasses import asdict, dataclass, field


@dataclass
class Object:
    id: int
    shape: str
    colour: str
    size: int                              # side of the bounding box, in pixels
    centre: tuple[int, int]                # (x, y)
    bbox: tuple[int, int, int, int]        # (x0, y0, x1, y1) of the drawn pixels, x1 and y1 exclusive
    area_px: int                           # pixels this object covers, measured from its own mask
    name: str | None = None                # the spec's name for it, if it was a named object


@dataclass
class Scene:
    width: int
    height: int
    seed: int
    spec: dict                             # the spec the scene was made from
    objects: list[Object] = field(default_factory=list)
    background: str = "white"
    index: int | None = None               # position in its set or stream
    image: str | None = None               # image file name, beside this record, once written

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, text: str) -> "Scene":
        d = json.loads(text)
        objects = [
            Object(**{**o, "centre": tuple(o["centre"]), "bbox": tuple(o["bbox"])})
            for o in d.pop("objects")
        ]
        return cls(**d, objects=objects)
