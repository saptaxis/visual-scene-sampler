from visual_scene_sampler.draw import Placement, draw
from visual_scene_sampler.record import Scene
from visual_scene_sampler.view import TEXT_WIDTH, grid, panel


def _scene():
    image, objects = draw(448, 448, [Placement("circle", "red", 50, (100, 100))])
    return image, Scene(448, 448, seed=0, spec={}, objects=objects)


def test_panel_is_image_beside_record():
    image, scene = _scene()
    p = panel(image, scene)
    assert p.size == (448 + TEXT_WIDTH, 448)


def test_grid_lays_panels_in_rows():
    p = panel(*_scene())
    g = grid([p] * 5, columns=2)
    assert g.size == (2 * p.width, 3 * p.height)
