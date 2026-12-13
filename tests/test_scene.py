import numpy as np
import pytest

from visual_scene_sampler.scene import Count, Obj, Spec, SpecError, make_scene
from visual_scene_sampler.shapes import BACKGROUNDS


def test_same_spec_and_seed_give_the_same_scene():
    a_image, a = make_scene(Spec(), seed=3)
    b_image, b = make_scene(Spec(), seed=3)
    assert a == b
    assert np.array_equal(np.asarray(a_image), np.asarray(b_image))


def test_different_seeds_give_different_scenes():
    assert make_scene(Spec(count=5), seed=1)[1] != make_scene(Spec(count=5), seed=2)[1]


@pytest.mark.parametrize("count", range(1, 10))
def test_an_exact_count_is_honoured(count):
    for seed in range(5):
        _, scene = make_scene(Spec(count=count), seed)
        assert len(scene.objects) == count


def test_an_open_count_stays_in_range():
    counts = {len(make_scene(Spec(count_range=(2, 4)), s)[1].objects) for s in range(40)}
    assert counts == {2, 3, 4}


def _matching(scene, shape=None, colour=None):
    return sum((shape is None or o.shape == shape) and (colour is None or o.colour == colour)
               for o in scene.objects)


def test_counts_on_a_colour_are_exact():
    for seed in range(10):
        _, scene = make_scene(Spec(count=7, counts=[Count(colour="red", n=2), Count(colour="blue", n=0)]), seed)
        assert _matching(scene, colour="red") == 2
        assert _matching(scene, colour="blue") == 0
        assert len(scene.objects) == 7


def test_counts_on_a_shape_and_on_a_combination_are_exact():
    spec = Spec(count=6, counts=[Count(shape="circle", n=1), Count(shape="square", colour="red", n=2)])
    for seed in range(10):
        _, scene = make_scene(spec, seed)
        assert _matching(scene, shape="circle") == 1
        assert _matching(scene, shape="square", colour="red") == 2


def test_a_count_of_zero_forbids_a_combination():
    for seed in range(10):
        _, scene = make_scene(Spec(count=8, counts=[Count(shape="circle", colour="red", n=0)]), seed)
        assert _matching(scene, shape="circle", colour="red") == 0


def test_an_open_total_grows_to_fit_the_counts():
    for seed in range(10):
        _, scene = make_scene(Spec(count_range=(1, 9), counts=[Count(colour="red", n=4)]), seed)
        assert 4 <= len(scene.objects) <= 9


def test_counts_that_contradict_raise():
    spec = Spec(count=5, counts=[Count(colour="red", n=1), Count(shape="circle", colour="red", n=2)])
    with pytest.raises(SpecError, match="counts"):
        make_scene(spec, seed=0)


def test_a_count_needs_a_description():
    with pytest.raises(SpecError, match="shape or a colour"):
        make_scene(Spec(count=3, counts=[Count(n=1)]), seed=0)


def test_only_the_allowed_shapes_are_used():
    for seed in range(10):
        _, scene = make_scene(Spec(count=9), seed)
        assert {o.shape for o in scene.objects} <= {"circle", "square", "triangle"}


def test_objects_do_not_overlap_and_stay_inside():
    for seed in range(20):
        _, scene = make_scene(Spec(count=9), seed)
        boxes = [o.bbox for o in scene.objects]
        for x0, y0, x1, y1 in boxes:
            assert 0 <= x0 and 0 <= y0 and x1 <= 448 and y1 <= 448
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


def test_an_impossible_spec_raises_a_clear_error():
    with pytest.raises(SpecError, match="could not place"):
        make_scene(Spec(count=9, size_range=(200, 220)), seed=0)


def test_counts_larger_than_the_total_raise():
    with pytest.raises(SpecError, match="ask for at least 3"):
        make_scene(Spec(count=2, counts=[Count(colour="red", n=3)]), seed=0)


def test_the_record_keeps_its_spec_and_seed():
    _, scene = make_scene(Spec(count=4), seed=11)
    assert scene.seed == 11
    assert scene.spec["count"] == 4


def test_white_is_the_default_background():
    image, scene = make_scene(Spec(count=1), seed=0)
    assert scene.background == "white"
    assert np.asarray(image)[0, 0].tolist() == [255, 255, 255]


def test_the_background_is_drawn_from_the_spec_and_recorded():
    seen = set()
    for seed in range(20):
        image, scene = make_scene(Spec(count=2, backgrounds=("light grey", "dark grey")), seed)
        assert np.asarray(image)[0, 0].tolist() == list(BACKGROUNDS[scene.background])
        seen.add(scene.background)
    assert seen == {"light grey", "dark grey"}


def test_a_background_too_close_to_an_object_colour_raises(monkeypatch):
    monkeypatch.setitem(BACKGROUNDS, "brick", (200, 50, 50))
    with pytest.raises(SpecError, match="too close"):
        make_scene(Spec(backgrounds=("brick",), colours=("red", "blue")), seed=0)


def test_every_background_stands_clear_of_every_colour():
    for bg in BACKGROUNDS:
        make_scene(Spec(count=3, backgrounds=(bg,)), seed=0)    # raises if any pair is too close


def _named(scene, name):
    (obj,) = [o for o in scene.objects if o.name == name]
    return obj


def test_a_named_object_keeps_what_is_pinned():
    # a pinned shape may be one the spec does not let the generator choose
    spec = Spec(count=4, objects={"a": Obj(shape="star", colour="red", size=70)})
    for seed in range(10):
        _, scene = make_scene(spec, seed)
        a = _named(scene, "a")
        assert (a.shape, a.colour, a.size) == ("star", "red", 70)
        assert sum(o.name is not None for o in scene.objects) == 1


def test_what_a_named_object_leaves_open_is_drawn_from_the_spec():
    spec = Spec(count=3, objects={"a": Obj(colour="blue")}, shapes=("square",))
    _, scene = make_scene(spec, seed=0)
    assert _named(scene, "a").shape == "square"


def test_two_named_objects_may_look_alike():
    spec = Spec(count=5, objects={"a": Obj(shape="square", colour="blue"),
                                  "b": Obj(shape="square", colour="blue")})
    _, scene = make_scene(spec, seed=0)
    assert _named(scene, "a").shape == _named(scene, "b").shape == "square"


def test_named_objects_count_towards_counts():
    spec = Spec(count=6, objects={"a": Obj(colour="red")}, counts=[Count(colour="red", n=1)])
    for seed in range(10):
        _, scene = make_scene(spec, seed)
        assert [o.name for o in scene.objects if o.colour == "red"] == ["a"]


def test_more_named_objects_than_the_total_raise():
    with pytest.raises(SpecError, match="ask for at least 2"):
        make_scene(Spec(count=1, objects={"a": Obj(), "b": Obj()}), seed=0)


def test_an_unknown_shape_on_a_named_object_raises():
    with pytest.raises(SpecError, match="unknown"):
        make_scene(Spec(count=2, objects={"a": Obj(shape="hexagon")}), seed=0)


def _gap(a, b, relation):
    """How far apart two recorded boxes are in a relation's direction; negative if it fails."""
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a.bbox, b.bbox
    return {"left of": bx0 - ax1, "right of": ax0 - bx1, "above": by0 - ay1, "below": ay0 - by1}[relation]


@pytest.mark.parametrize("relation", ["left of", "right of", "above", "below"])
def test_a_relation_holds_with_its_margin(relation):
    spec = Spec(count=5, objects={"a": Obj(), "b": Obj()}, relations=[("a", relation, "b")])
    for seed in range(20):
        _, scene = make_scene(spec, seed)
        assert _gap(_named(scene, "a"), _named(scene, "b"), relation) >= 20


def test_several_relations_hold_together():
    spec = Spec(count=6, objects={"a": Obj(), "b": Obj(), "c": Obj()},
                relations=[("a", "left of", "b"), ("b", "above", "c")])
    for seed in range(20):
        _, scene = make_scene(spec, seed)
        a, b, c = (_named(scene, n) for n in "abc")
        assert _gap(a, b, "left of") >= 20 and _gap(b, c, "above") >= 20


def test_contradicting_relations_raise():
    spec = Spec(count=3, objects={"a": Obj(), "b": Obj(), "c": Obj()},
                relations=[("a", "left of", "b"), ("b", "left of", "c"), ("a", "right of", "c")])
    with pytest.raises(SpecError, match="contradict"):
        make_scene(spec, seed=0)


def test_a_relation_must_name_named_objects():
    with pytest.raises(SpecError, match="not a named object"):
        make_scene(Spec(count=2, objects={"a": Obj()}, relations=[("a", "left of", "z")]), seed=0)


def test_an_unknown_relation_raises():
    spec = Spec(count=2, objects={"a": Obj(), "b": Obj()}, relations=[("a", "near", "b")])
    with pytest.raises(SpecError, match="unknown relation"):
        make_scene(spec, seed=0)


def _inside(o, region, w=448, h=448, m=20):
    x0, y0, x1, y1 = o.bbox
    left, top = "left" in region, "top" in region
    return ((x1 <= w / 2 - m) if left else (x0 >= w / 2 + m)) and \
           ((y1 <= h / 2 - m) if top else (y0 >= h / 2 + m))


@pytest.mark.parametrize("region", ["top left", "top right", "bottom left", "bottom right"])
def test_an_object_stays_well_inside_its_region(region):
    spec = Spec(count=5, objects={"a": Obj()}, relations=[("a", "in", region)])
    for seed in range(20):
        _, scene = make_scene(spec, seed)
        assert _inside(_named(scene, "a"), region)


def test_regions_and_relations_hold_together():
    spec = Spec(count=4, objects={"a": Obj(), "b": Obj()},
                relations=[("a", "in", "bottom right"), ("b", "above", "a")])
    for seed in range(20):
        _, scene = make_scene(spec, seed)
        a, b = _named(scene, "a"), _named(scene, "b")
        assert _inside(a, "bottom right") and _gap(b, a, "above") >= 20


def test_an_unknown_region_raises():
    with pytest.raises(SpecError, match="unknown region"):
        make_scene(Spec(count=1, objects={"a": Obj()}, relations=[("a", "in", "middle")]), seed=0)


def test_an_object_too_big_for_its_region_raises():
    spec = Spec(count=1, objects={"a": Obj(size=220)}, relations=[("a", "in", "top left")])
    with pytest.raises(SpecError, match="could not place"):
        make_scene(spec, seed=0)


@pytest.mark.parametrize("count", range(1, 10))
def test_the_total_area_lands_within_tolerance_at_every_count(count):
    spec = Spec(count=count, size_range=(16, 200), total_area=12000)
    for seed in range(5):
        _, scene = make_scene(spec, seed)
        assert abs(sum(o.area_px for o in scene.objects) - 12000) <= 0.05 * 12000


def test_sizes_still_vary_under_an_area_target():
    spec = Spec(count=5, size_range=(16, 200), total_area=12000)
    _, scene = make_scene(spec, seed=0)
    assert len({o.size for o in scene.objects}) > 1


def test_a_pinned_size_holds_under_an_area_target():
    spec = Spec(count=4, size_range=(16, 200), total_area=12000, objects={"a": Obj(size=60)})
    _, scene = make_scene(spec, seed=0)
    assert _named(scene, "a").size == 60


def test_an_area_target_out_of_reach_raises():
    with pytest.raises(SpecError, match="total_area"):
        make_scene(Spec(count=9, total_area=500), seed=0)
