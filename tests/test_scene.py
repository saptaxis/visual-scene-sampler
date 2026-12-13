import numpy as np
import pytest

from visual_scene_sampler.scene import Spec, SpecError, make_scene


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


def test_colour_counts_are_honoured():
    for seed in range(10):
        _, scene = make_scene(Spec(count=7, colour_counts={"red": 2, "blue": 0}), seed)
        colours = [o.colour for o in scene.objects]
        assert colours.count("red") == 2
        assert colours.count("blue") == 0
        assert len(colours) == 7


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


def test_colour_counts_larger_than_the_count_raise():
    with pytest.raises(SpecError, match="colour_counts"):
        make_scene(Spec(count=2, colour_counts={"red": 3}), seed=0)


def test_the_record_keeps_its_spec_and_seed():
    _, scene = make_scene(Spec(count=4), seed=11)
    assert scene.seed == 11
    assert scene.spec["count"] == 4
