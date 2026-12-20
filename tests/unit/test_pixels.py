import numpy as np
import pytest

from conftest import H, W, make_scan, save
from defect_detection import pixels
from defect_detection.pixels import ImageError, image_size, open_pixels, read_window


@pytest.fixture
def scan(tmp_path, monkeypatch):
    monkeypatch.setattr(pixels, "RAW_WIDTH", W)
    a = make_scan(1)
    for ext in ("raw", "bmp", "png", "tiff", "jpg"):
        save(tmp_path / f"C_1.{ext}", a)
    return tmp_path, a


@pytest.mark.parametrize("ext", ["raw", "bmp", "png", "tiff"])
def test_lossless_formats_give_same_pixels(scan, ext):
    folder, a = scan
    assert image_size(folder / f"C_1.{ext}") == (W, H)
    assert np.array_equal(open_pixels(folder / f"C_1.{ext}"), a)


def test_raw_and_bmp_are_memory_mapped(scan):
    folder, _ = scan
    assert isinstance(open_pixels(folder / "C_1.raw"), np.memmap)
    assert isinstance(open_pixels(folder / "C_1.bmp").base, np.memmap)


def test_jpg_is_close(scan):
    folder, a = scan
    diff = np.abs(open_pixels(folder / "C_1.jpg").astype(int) - a.astype(int))
    assert diff.mean() < 3


def test_truncated_raw_is_refused(scan):
    folder, _ = scan
    (folder / "C_2.raw").write_bytes(b"\x00" * (W * 3 + 5))
    with pytest.raises(ImageError) as e:
        open_pixels(folder / "C_2.raw")
    assert e.value.reason == "tronque"


def test_truncated_bmp_is_refused(scan):
    folder, _ = scan
    data = (folder / "C_1.bmp").read_bytes()
    (folder / "C_3.bmp").write_bytes(data[: len(data) // 2])
    with pytest.raises(ImageError) as e:
        image_size(folder / "C_3.bmp")
    assert e.value.reason == "tronque"


def test_unreadable_png_is_refused(scan):
    folder, _ = scan
    (folder / "C_4.png").write_bytes(b"pas une image")
    with pytest.raises(ImageError) as e:
        image_size(folder / "C_4.png")
    assert e.value.reason == "illisible"


def test_read_window(scan):
    folder, a = scan
    px = open_pixels(folder / "C_1.raw")
    assert np.array_equal(read_window(px, 10, 20, 32), a[20:52, 10:42])
    with pytest.raises(ValueError):
        read_window(px, W - 10, 0, 32)
