import numpy as np

from conftest import gamma_rot, make_scan
from defect_detection.matching import match, reduce_mean, thumbnail

THR, MARGIN = 0.90, 0.05


def f32(a):
    return a.astype(np.float32)


def test_same_scan_matches_itself():
    a = make_scan(1)
    ok, op, score = match(f32(a), f32(a), THR, MARGIN)
    assert ok and op == "id" and score > 0.99


def test_rotated_gamma_variant_is_recognised_with_its_orientation():
    a = make_scan(1)
    variant = gamma_rot(a)[..., 0]  # tournée d'un quart de tour horaire
    ok, op, score = match(f32(a), f32(variant), THR, MARGIN)
    assert ok and op == "rot90ccw" and score > THR


def test_flipped_copy_is_recognised():
    a = make_scan(1)
    ok, op, _ = match(f32(a), f32(a[::-1]), THR, MARGIN)
    assert ok and op == "flip_v"


def test_two_scans_of_the_same_part_are_separated():
    ok, _, score = match(f32(make_scan(2)), f32(make_scan(3)), THR, MARGIN)
    assert not ok and score < 0.5


def test_doubtful_case_is_separated():
    a, b = f32(make_scan(2)), f32(make_scan(3))
    ok, _, score = match(a, 0.6 * a + 0.4 * b, THR, MARGIN)
    assert not ok and 0.5 < score < THR


def test_incompatible_sizes_do_not_match():
    a = make_scan(1)
    ok, op, _ = match(f32(a), f32(a[:200]), THR, MARGIN)
    assert not ok and op is None


def test_reduce_mean():
    a = np.arange(16, dtype=np.uint8).reshape(4, 4)
    assert np.allclose(reduce_mean(a, 2), [[2.5, 4.5], [10.5, 12.5]])
    assert reduce_mean(a, 1).dtype == np.float32


def test_thumbnail_cache(dataset, tmp_path):
    path = dataset.raw / "20250101" / "C_1.png"
    cache = tmp_path / "cache"
    first = thumbnail(path, cache, thumb_short=32)
    assert first.shape == (80, 32)
    assert len(list(cache.glob("*.npy"))) == 1
    assert np.array_equal(thumbnail(path, cache, thumb_short=32), first)
