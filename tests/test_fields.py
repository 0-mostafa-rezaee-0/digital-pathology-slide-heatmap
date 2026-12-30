import numpy as np
import pytest

from slidemap.fields import (FieldMap, between_fields_interval, category, field_map, hottest, pick_apart, slide_index,
                             strata, wilson)


def scatter(n=4000, size=2000.0, share=0.2, seed=1):
    rng = np.random.default_rng(seed)
    return rng.uniform(0, size, n), rng.uniform(0, size, n), rng.random(n) < share


def test_field_map_counts_exactly_the_cells_in_the_circle():
    x, y, p = scatter()
    fm = field_map(x, y, p, radius=200, min_cells=1, min_tissue=0)
    for i in (0, len(fm) // 2, len(fm) - 1):
        near = (x - fm.x[i]) ** 2 + (y - fm.y[i]) ** 2 <= 200**2
        assert fm.n[i] == near.sum()
        assert fm.k[i] == p[near].sum()


def test_grid_points_follow_step_and_offset():
    x, y, p = scatter()
    fm = field_map(x, y, p, radius=200, step=50, offset=(10, 20), min_cells=1)
    assert np.allclose((fm.x - 10) % 50, 25) and np.allclose((fm.y - 20) % 50, 25)


def test_sparse_places_are_dropped():
    x, y, p = scatter(n=200)
    assert len(field_map(x, y, p, radius=100, min_cells=100)) == 0


def test_no_cells_gives_an_empty_map():
    assert len(field_map([], [], [])) == 0


def test_hot_corner_is_found():
    x, y, _ = scatter()
    hot = (x > 1500) & (y > 1500)
    fm = field_map(x, y, hot, radius=200)
    i = hottest(fm)
    assert fm.x[i] > 1500 and fm.y[i] > 1500 and fm.index[i] == 100


def test_no_positive_cell_means_zero_everywhere():
    x, y, _ = scatter()
    assert field_map(x, y, np.zeros(len(x), bool)).index.max() == 0


def test_slide_index():
    assert slide_index([True, False, False, False]) == 25
    assert np.isnan(slide_index([]))


def test_picked_fields_do_not_overlap_when_there_is_room():
    x, y, p = scatter(n=20000, size=5000)
    fm = field_map(x, y, p, radius=250)
    c = pick_apart(fm, 5, np.random.default_rng(0))
    d = np.hypot(fm.x[c][:, None] - fm.x[c], fm.y[c][:, None] - fm.y[c]) + np.eye(5) * 1e9
    assert d.min() >= 500


def test_pick_apart_still_answers_on_a_tiny_piece():
    x, y, p = scatter(n=2000, size=400)
    fm = field_map(x, y, p, radius=250)
    assert len(pick_apart(fm, 5, np.random.default_rng(0))) == 5


def test_strata_are_equal_and_ordered():
    fm = FieldMap(np.arange(8.0), np.zeros(8), np.full(8, 100.0), np.array([5, 1, 7, 3, 8, 2, 6, 4.0]), 1)
    s = strata(fm)
    assert np.bincount(s).tolist() == [2, 2, 2, 2]
    assert fm.index[s == 0].max() < fm.index[s == 3].min()


@pytest.mark.parametrize("value,group", [(0, 0), (5, 0), (5.1, 1), (29.9, 1), (30, 2), (90, 2)])
def test_groups_follow_the_published_wording(value, group):
    assert category(value) == group


def test_wilson_known_values():
    lo, hi = wilson(0, 100)
    assert lo == 0 and hi == pytest.approx(3.70, abs=0.01)
    lo, hi = wilson(50, 100)
    assert (lo, hi) == (pytest.approx(40.38, abs=0.01), pytest.approx(59.62, abs=0.01))


def test_interval_between_fields_by_hand():
    # Two fields, 10% and 30% of 100 cells. Pooled 20%. Residuals -10 and +10.
    # Error: sqrt(2 / 1 * 200) / 200 = 0.1, times t(1) = 12.706, clipped to 0..100.
    assert between_fields_interval([10, 30], [100, 100]) == (0.0, 100.0)
    lo, hi = between_fields_interval([10, 30, 20], [100, 100, 100])
    half = 4.3027 * np.sqrt(1.5 * 200) / 300 * 100
    assert hi - 20 == pytest.approx(half, abs=0.01)


def test_agreeing_fields_never_claim_more_than_their_cells():
    assert between_fields_interval([0, 0], [200, 300]) == pytest.approx(wilson(0, 500), abs=1e-9)
    assert between_fields_interval([40, 40], [200, 200]) == pytest.approx(wilson(80, 400), abs=1e-9)


def test_one_field_cannot_show_disagreement():
    assert between_fields_interval([10], [100]) == (0.0, 100.0)


def test_fields_that_are_mostly_glass_are_dropped():
    x, y, p = scatter()
    fm = field_map(x, y, p, radius=300, min_cells=1)
    everywhere = field_map(x, y, p, radius=300, min_cells=1, min_tissue=0)
    assert fm.x.min() > -50 and fm.x.max() < 2050 and len(fm) < len(everywhere)
    # Other nuclei count as tissue too: with a full neighbour on the left, the edge is no edge.
    more = field_map(x, y, p, radius=300, min_cells=1, tissue=(np.r_[x, x - 2000], np.r_[y, y]))
    assert more.x.min() < fm.x.min()
