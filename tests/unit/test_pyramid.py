import io as _io

import numpy as np
import pytest
from PIL import Image

from conftest import save, snapshot
from defect_detection.pyramid import TILE, Pyramid, halve, n_levels, view_block, view_box

W, H = 2100, 1300  # pièce déjà couchée : pas de quart de tour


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

    assert info["rotated"] is False and (info["scan_width"], info["scan_height"]) == (W, H)
    full = decode(pyramid.tile(12, 2, 1))  # niveau du scan entier
    assert full.shape == (TILE, TILE)
    assert np.abs(full.astype(int) - a[512:1024, 1024:1536]).mean() < 3  # JPEG
    edge = decode(pyramid.tile(12, 4, 2))  # dernier morceau, plus petit
    assert edge.shape == (H - 2 * TILE, W - 4 * TILE)

    half = pyramid.region(11, 0, 0)
    assert half.shape == (TILE, TILE)
    assert np.array_equal(half, a[:1024:2, :1024:2])  # aplats : la moyenne redonne la valeur
    tiny = pyramid.region(9, 0, 0)  # au-delà des niveaux construits : réduit à la volée
    assert tiny.shape == (H // 8, W // 8)

    assert pyramid.tile(12, 5, 0) is None and pyramid.tile(13, 0, 0) is None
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


def test_portrait_scan_is_shown_lying_down(tmp_path):
    rng = np.random.default_rng(1)
    a = np.kron(rng.integers(40, 220, size=(60, 30)).astype(np.uint8), np.ones((20, 20), np.uint8))
    path = tmp_path / "raw" / "C_8.png"  # 600 de large, 1 200 de haut
    save(path, a)
    pyramid = Pyramid(path, tmp_path / "cache", 600, 1200)
    info = pyramid.describe()
    assert info["rotated"] is True
    assert (info["width"], info["height"], info["scan_width"], info["scan_height"]) == (
        1200,
        600,
        600,
        1200,
    )
    shown = np.rot90(a, 1)  # quart de tour : le haut du scan arrive à gauche
    assert np.array_equal(pyramid.region(info["max_level"], 0, 0), shown[:TILE, :TILE])
    assert np.array_equal(pyramid.region(info["max_level"], 2, 1), shown[TILE:, 2 * TILE :])
    assert decode(pyramid.overview(max_side=300)).shape == (150, 300)

    # Un extrait reprend la même zone que l'affichage, réduit à la taille demandée.
    extract = decode(pyramid.crop([200, 100, 600, 300], side=100))
    assert extract.shape == (50, 100)
    assert abs(float(extract.mean()) - float(shown[100:300, 200:600].mean())) < 3
    assert pyramid.crop([600, 100, 200, 300]) is None

    # Un point du scan (x, y) s'affiche en (y, largeur - x).
    assert view_box([100, 200, 140, 260], 600, True) == [200, 460, 260, 500]
    assert view_box([100, 200, 140, 260], 600, False) == [100, 200, 140, 260]
    block = np.arange(6).reshape(2, 3)
    i, j, v = view_block(5, 7, block, 20, True)
    assert (i, j) == (20 - 10, 5) and np.array_equal(v, np.rot90(block, 1))
    whole = np.zeros((9, 20))
    whole[5:7, 7:10] = block
    assert np.array_equal(np.rot90(whole, 1)[i : i + 3, j : j + 2], v)  # même bloc, même endroit
