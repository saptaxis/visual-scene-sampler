import numpy as np

from visual_scene_sampler.sampler import balance_report, example_seed, read_set, stream, write_set
from visual_scene_sampler.scene import Spec


def counts_1_to_9(i: int) -> Spec:
    return Spec(count=1 + i % 9)


def test_example_seeds_are_stable_and_distinct():
    assert example_seed(0, 5) == example_seed(0, 5)
    seeds = {example_seed(s, i) for s in range(3) for i in range(100)}
    assert len(seeds) == 300


def test_any_example_can_be_regenerated_alone():
    full = list(stream(counts_1_to_9, set_seed=1, n=10))
    alone = list(stream(counts_1_to_9, set_seed=1, n=1, start=7))
    assert alone[0][2] == full[7][2]


def test_a_written_set_reads_back_the_same(tmp_path):
    written = list(stream(counts_1_to_9, set_seed=2, n=5))
    write_set(tmp_path, counts_1_to_9, set_seed=2, n=5)
    read = list(read_set(tmp_path))
    assert [s for _, s in read] == [s for _, _, s in written]
    assert np.array_equal(np.asarray(read[3][0]), np.asarray(written[3][1]))


def test_balance_report_counts_each_field():
    scenes = [s for _, _, s in stream(counts_1_to_9, set_seed=0, n=90)]
    report = balance_report(scenes)
    assert report["objects per scene"] == {n: 10 for n in range(1, 10)}
    assert sum(report["shape"].values()) == sum(range(1, 10)) * 10
