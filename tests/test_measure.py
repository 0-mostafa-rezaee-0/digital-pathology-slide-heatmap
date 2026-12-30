import json

import numpy as np
import pytest

from slidemap.counter import is_counted, is_positive, is_scorable, is_tumour_like
from slidemap.haze import haze_at, haze_map
from slidemap.nuclei import Cells, describe
from slidemap.pipeline import load, save
from slidemap.stain import DAB, HAEMATOXYLIN, optical_density, unmix, white_point
from slidemap.stainqc import nuclear_share
from slidemap.tissue import tiles_to_read, tissue_mask
from slidemap.tumour import NAMES, WEIGHTS, features, probability

WHITE = np.array([240.0, 240.0, 240.0])


def paint(od):
    """The colour that a given optical density leaves on white glass."""
    return np.clip(np.round(WHITE * 10 ** -np.asarray(od)), 0, 255).astype(np.uint8)


def ellipse(h, w, cy, cx, a, b, angle=0.0):
    y, x = np.mgrid[:h, :w]
    u = (x - cx) * np.cos(angle) + (y - cy) * np.sin(angle)
    v = -(x - cx) * np.sin(angle) + (y - cy) * np.cos(angle)
    return (u / a) ** 2 + (v / b) ** 2 <= 1


def two_nuclei():
    labels = np.zeros((80, 120), int)
    labels[ellipse(80, 120, 40, 30, 12, 12)] = 3
    labels[ellipse(80, 120, 40, 85, 24, 8, 0.5)] = 9
    rgb = np.full((80, 120, 3), 240, np.uint8)
    rgb[labels == 3] = paint(0.5 * HAEMATOXYLIN / np.linalg.norm(HAEMATOXYLIN))
    rgb[labels == 9] = paint(0.8 * DAB / np.linalg.norm(DAB))
    return labels, rgb


def test_describe_measures_place_size_shape_and_stain():
    c = describe(*two_nuclei(), WHITE, mpp=0.5)
    assert len(c) == 2
    assert c.x == pytest.approx([15.25, 42.75], abs=0.1)
    assert c.y == pytest.approx([20.25, 20.25], abs=0.1)
    assert c.area == pytest.approx([np.pi * 36, np.pi * 48], rel=0.03)
    assert c.ecc == pytest.approx([0, np.sqrt(1 - (8 / 24) ** 2)], abs=0.12)
    assert c.angle[1] == pytest.approx(0.5, abs=0.03)
    assert c.haem[0] == pytest.approx(0.5, abs=0.02) and c.dab[0] == pytest.approx(0, abs=0.02)
    assert c.dab[1] == pytest.approx(0.8, abs=0.02)
    assert is_positive(c).tolist() == [False, True]


def test_haze_is_taken_off_but_black_nuclei_stay():
    c = describe(*two_nuclei(), WHITE)
    c.dab[:], c.haem[:] = [0.4, 0.5], [0.2, 0.9]
    assert is_positive(c).tolist() == [True, True]
    c.haze[:] = 0.3
    assert is_positive(c).tolist() == [False, True]
    assert not is_counted(c).any() and not is_scorable(c).any()


class Painted:
    """A stand-in for a slide: clear tissue on the left, brown haze on the right, dark nuclei everywhere."""

    def read(self, x, y, w, h, mpp):
        yy, xx = np.mgrid[:h, :w] * mpp
        xx, yy = xx + x, yy + y
        dab = np.where(xx > 960, 0.3, 0.02)
        dab[((xx % 24) < 8) & ((yy % 24) < 12)] = 1.0
        return paint(dab[..., None] * DAB / np.linalg.norm(DAB))


def test_haze_map_reads_between_the_nuclei():
    mask = np.ones((120, 240), bool)
    grid = haze_map(Painted(), mask, 8.0, WHITE)
    assert grid.shape == (20, 40)
    assert np.allclose(grid[:, :19], 0.02, atol=0.01) and np.allclose(grid[:, 21:], 0.3, atol=0.01)
    assert haze_at(grid, [200, 1700], [400, 400]) == pytest.approx([0.02, 0.3], abs=0.01)


def test_haze_outside_the_tissue_borrows_the_nearest_box():
    grid = np.full((4, 4), np.nan)
    assert haze_at(grid, [10.0], [10.0]) == 0
    grid[1, 1] = 0.2
    assert haze_at(grid, [170.0], [170.0]) == pytest.approx(0.2, abs=1e-6)


def test_an_empty_tile_has_no_cells():
    assert len(describe(np.zeros((10, 10), int), np.zeros((10, 10, 3), np.uint8), WHITE)) == 0


def test_a_black_nucleus_counts_as_positive():
    # Heavy brown goes black and loses its hue. A rule based on hue alone would miss it.
    labels = np.ones((20, 20), int)
    c = describe(labels, np.full((20, 20, 3), 12, np.uint8), WHITE)
    assert is_positive(c)[0]


def test_unmix_recovers_the_amounts():
    h, d = HAEMATOXYLIN / np.linalg.norm(HAEMATOXYLIN), DAB / np.linalg.norm(DAB)
    a, b = unmix((0.3 * h + 0.6 * d)[None].astype(np.float32))
    assert (a[0], b[0]) == (pytest.approx(0.3, abs=1e-4), pytest.approx(0.6, abs=1e-4))


def test_white_point_uses_the_glass():
    rgb = np.full((50, 50, 3), 100, np.uint8)
    rgb[:20] = (230, 228, 245)
    assert white_point(rgb, np.arange(50)[:, None].repeat(50, 1) < 20).tolist() == [230, 228, 245]
    assert optical_density(np.array([[230, 228, 245]], np.uint8), white_point(rgb, None)).max() < 0.01


def test_tissue_is_found_and_glass_and_dust_are_not():
    rng = np.random.default_rng(0)
    rgb = np.full((300, 300, 3), (230, 228, 243), float) + rng.normal(0, 1, (300, 300, 1))
    body = ellipse(300, 300, 150, 150, 90, 40)
    rgb[body] = (np.array([170, 160, 210]) + rng.normal(0, 25, (300, 300, 1)))[body]
    rgb[20:24, 20:24] = 60
    m = tissue_mask(np.clip(rgb, 0, 255).astype(np.uint8), 8.0)
    assert (m & body).sum() / body.sum() > 0.95
    assert m.sum() < 1.25 * body.sum()
    assert not m[10:35, 10:35].any()


def test_blank_scan_has_no_tissue():
    rgb = np.clip(np.random.default_rng(0).normal(235, 1, (200, 200, 3)), 0, 255).astype(np.uint8)
    assert not tissue_mask(rgb, 8.0).any()


def test_only_tiles_with_tissue_are_read():
    m = np.zeros((100, 100), bool)
    m[60:90, 10:20] = True
    assert tiles_to_read(m, 8.0, 400.0) == [(0, 1)]


def test_tumour_filter_prefers_large_round_nuclei_in_company():
    r = np.random.default_rng(0)
    x, y = r.uniform(0, 300, 300), r.uniform(0, 300, 300)
    big, small = probability(x, y, np.full(300, 60.0), np.full(300, 0.6)), probability(x, y, np.full(300, 15.0), np.full(300, 0.5))
    assert np.median(big) > 0.8 and np.median(small) < 0.2


def test_tumour_filter_ignores_stain_and_survives_few_cells():
    assert "dab" not in " ".join(NAMES) and len(json.loads(WEIGHTS.read_text())["coef"]) == len(NAMES)
    assert len(probability([], [], [], [])) == 0
    for n in (1, 2, 5):
        assert np.isfinite(features(np.arange(n), np.zeros(n), np.full(n, 40.0), np.full(n, 0.5))).all()


def test_nuclear_share():
    c = describe(*two_nuclei(), WHITE, mpp=0.5)
    brown = float(c.area[1])
    assert nuclear_share(c, brown * 4) == pytest.approx(0.25)
    assert nuclear_share(c, brown / 2) == 1 and nuclear_share(c, 0) == 1


def test_cells_survive_saving(tmp_path):
    c = describe(*two_nuclei(), WHITE)
    save(tmp_path / "a.npz", c, {"mpp": 0.25})
    d, info = load(tmp_path / "a.npz")
    assert info == {"mpp": 0.25} and np.array_equal(c.x, d.x) and np.array_equal(is_tumour_like(c), is_tumour_like(d))


def test_join_and_take():
    c = describe(*two_nuclei(), WHITE)
    assert len(Cells.join([c, c])) == 4 and len(c.take(c.dab > 0.5)) == 1 and len(Cells.join([])) == 0
