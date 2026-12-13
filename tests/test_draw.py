import math

import numpy as np
import pytest

from visual_scene_sampler.draw import Placement, draw
from visual_scene_sampler.shapes import COLOURS, SHAPES, polygon_area, shape_outline

SIZE = 60


def expected_area(shape: str, size: int) -> float:
    if shape == "circle":
        return math.pi * (size / 2) ** 2
    return polygon_area(shape_outline(shape, (0, 0), size))


@pytest.mark.parametrize("shape", list(SHAPES))
def test_measured_area_is_what_was_drawn(shape):
    image, objects = draw(448, 448, [Placement(shape, "red", SIZE, (200, 200))])
    red = np.all(np.asarray(image) == COLOURS["red"], axis=-1)
    assert objects[0].area_px == np.count_nonzero(red)


@pytest.mark.parametrize("shape", list(SHAPES))
def test_drawn_area_is_close_to_geometric_area(shape):
    # PIL fills boundary pixels, so straight edges add about one pixel row each.
    _, objects = draw(448, 448, [Placement(shape, "red", SIZE, (200, 200))])
    assert objects[0].area_px == pytest.approx(expected_area(shape, SIZE), rel=0.1)


def test_objects_get_ids_bboxes_and_their_colour():
    placements = [
        Placement("circle", "red", 50, (100, 100)),
        Placement("square", "blue", 40, (300, 300)),
    ]
    image, objects = draw(448, 448, placements)
    assert [o.id for o in objects] == [0, 1]
    assert objects[1].bbox == (280, 280, 321, 321)       # PIL fills the boundary row too
    pixels = np.asarray(image)
    assert tuple(pixels[300, 300]) == (0, 0, 255)       # inside the blue square
    assert tuple(pixels[5, 5]) == (255, 255, 255)       # background


def test_bbox_is_tight_to_the_drawn_shape():
    _, objects = draw(448, 448, [Placement("star", "red", 90, (224, 224))])
    x0, y0, x1, y1 = objects[0].bbox
    assert y0 == 224 - 45            # the top point reaches the top of the box
    assert y1 < 224 + 45             # the lower points do not reach the bottom
