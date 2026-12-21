import io as _io

import numpy as np
import pytest
from PIL import Image

from conftest import save, snapshot
from defect_detection.pyramid import TILE, Pyramid, halve, n_levels

W, H = 1300, 2100


@pytest.fixture
def scan(tmp_path):
    rng = np.random.default_rng(0)
    low = rng.integers(40, 220, size=(H // 20, W // 20)).astype(np.uint8)
    a = np.kron(low, np.ones((20, 20), dtype=np.uint8))  # aplats de 20 px : faciles à vérifier
    path = tmp_path / "raw" / "C_9.png"
    save(path, a)
    return path, a


def decode(data: bytes) -> np.ndarray:
    return np.asarray(Image.open(_io.BytesIO(data)))


def test_halve_averages_blocks_of_four():
    a = np.array([[0, 2, 10, 10], [2, 4, 10, 14]], dtype=np.uint8)
    out = np.zeros((1, 2), dtype=np.uint8)
    halve(a, out)
    assert out.tolist() == [[2, 11]]


def test_number_of_levels():
    assert n_levels(1300, 2100) == 1  # 650 x 1050, puis 325 serait trop petit
    assert n_levels(16384, 45000) == 5
    assert n_levels(400, 400) == 0


def test_tiles_at_full_resolution_and_reduced(scan, tmp_path):
    path, a = scan
    pyramid = Pyramid(path, tmp_path / "cache", W, H)
    info = pyramid.describe()
    assert (info["width"], info["height"], info["tile_size"], info["max_level"]) == (W, H, TILE, 12)

    full = decode(pyramid.tile(12, 1, 2))  # niveau du scan entier
    assert full.shape == (TILE, TILE)
    assert np.abs(full.astype(int) - a[1024:1536, 512:1024]).mean() < 3  # JPEG
    edge = decode(pyramid.tile(12, 2, 4))  # dernier morceau, plus petit
    assert edge.shape == (H - 4 * TILE, W - 2 * TILE)

    half = pyramid.region(11, 0, 0)
    assert half.shape == (TILE, TILE)
    assert np.array_equal(half, a[:1024:2, :1024:2])  # aplats : la moyenne redonne la valeur
    tiny = pyramid.region(9, 0, 0)  # au-delà des niveaux construits : réduit à la volée
    assert tiny.shape == (H // 8, W // 8)

    assert pyramid.tile(12, 3, 0) is None and pyramid.tile(13, 0, 0) is None
    assert pyramid.tile(12, -1, 0) is None


def test_levels_are_cached_and_raw_is_untouched(scan, tmp_path):
    path, _ = scan
    before = snapshot(path.parent)
    pyramid = Pyramid(path, tmp_path / "cache", W, H)
    assert not pyramid.built
    pyramid.build()
    assert pyramid.built and sorted(p.name for p in (tmp_path / "cache").iterdir()) == ["L1.npy"]
    stamp = (tmp_path / "cache" / "L1.npy").stat().st_mtime_ns
    again = Pyramid(path, tmp_path / "cache", W, H)
    again.build()
    assert (tmp_path / "cache" / "L1.npy").stat().st_mtime_ns == stamp  # relu, pas refait
    assert np.array_equal(again.region(11, 0, 0), pyramid.region(11, 0, 0))
    assert snapshot(path.parent) == before


def test_overview_comes_from_the_coarse_copy_before_levels_are_built(scan, tmp_path):
    path, a = scan
    coarse = a[::4, ::4].astype(np.float32)  # réduit 4 fois
    pyramid = Pyramid(path, tmp_path / "cache", W, H, coarse, 4)
    part = pyramid.region(10, 0, 0)  # niveau réduit 4 fois : servi par la copie
    assert np.array_equal(part, a[::4, ::4][:TILE, :TILE])
    assert not (tmp_path / "cache").exists()  # rien n'a été lu ni construit
    assert pyramid.region(8, 0, 0).shape == (H // 4 // 4, W // 4 // 4)
    pyramid.region(12, 0, 0)  # le détail, lui, demande le scan
    assert (tmp_path / "cache").exists() is False  # le niveau 0 ne construit rien
    pyramid.build()
    assert np.array_equal(pyramid.region(10, 0, 0)[:100, :100], a[::4, ::4][:100, :100])
