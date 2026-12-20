import numpy as np
import pytest

from defect_detection.orientation import OPS, apply_array, apply_points, out_size

INVERSE = {
    "id": "id",
    "rot90cw": "rot90ccw",
    "rot180": "rot180",
    "rot90ccw": "rot90cw",
    "flip_h": "flip_h",
    "flip_v": "flip_v",
    "transpose": "transpose",
    "antitranspose": "antitranspose",
}


@pytest.mark.parametrize("op", OPS)
def test_points_follow_pixels(op):
    w, h = 7, 5
    a = np.arange(w * h).reshape(h, w)
    out = apply_array(a, op)
    assert out.shape[::-1] == out_size(op, w, h)
    for x, y in [(0, 0), (2, 1), (6, 4), (3, 3)]:
        (px, py) = apply_points([(x + 0.5, y + 0.5)], op, w, h)[0]
        assert out[int(py), int(px)] == a[y, x]


@pytest.mark.parametrize("op", OPS)
def test_round_trip(op):
    w, h = 7, 5
    pts = [(1.25, 3.5), (6.0, 0.0)]
    ow, oh = out_size(op, w, h)
    back = apply_points(apply_points(pts, op, w, h), INVERSE[op], ow, oh)
    assert back == pts


def test_unknown_orientation():
    with pytest.raises(ValueError):
        apply_points([(0, 0)], "diagonale", 2, 2)
    with pytest.raises(ValueError):
        out_size("diagonale", 2, 2)
