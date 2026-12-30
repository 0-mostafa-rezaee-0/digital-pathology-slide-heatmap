import numpy as np
import pytest

from slidemap.fields import field_map, slide_index
from slidemap.sampling import (chance_hotspot, computer_hotspot, coverage, design_effect, other_category, random_fields,
                               reader_hotspot, smaller_biopsy, stratified_fields, winners_luck)

RNG = lambda: np.random.default_rng(3)


@pytest.fixture(scope="module")
def even():
    r = np.random.default_rng(1)
    return r.uniform(0, 4000, 20000), r.uniform(0, 4000, 20000), r.random(20000) < 0.2


@pytest.fixture(scope="module")
def patchy():
    r = np.random.default_rng(2)
    x, y = r.uniform(0, 4000, 20000), r.uniform(0, 4000, 20000)
    return x, y, r.random(20000) < np.where((x < 1000) & (y < 1000), 0.8, 0.1)


def test_even_tissue_keeps_its_promise(even):
    assert coverage(*even, 200, 1, 600, RNG())["covered"] == pytest.approx(0.95, abs=0.04)


def test_patchy_tissue_breaks_the_cell_interval_but_not_scattered_cells(patchy):
    assert coverage(*patchy, 200, 1, 400, RNG())["covered"] < 0.7
    assert coverage(*patchy, 200, 0, 400, RNG())["covered"] > 0.9


def test_fields_as_evidence_is_more_honest_on_patchy_tissue(patchy):
    cells = coverage(*patchy, 1000, 10, 300, RNG())["covered"]
    fields = coverage(*patchy, 1000, 10, 300, RNG(), method="fields")["covered"]
    assert fields > cells


def test_design_effect_is_one_for_even_tissue(even):
    c = coverage(*even, 200, 1, 800, RNG())
    assert design_effect(c["sd"], slide_index(even[2]), 200) == pytest.approx(1, abs=0.25)


def test_too_few_cells_is_said_and_not_guessed():
    x = np.arange(50.0)
    assert coverage(x, x, x > 10, 100, 1, 10, RNG())["covered"] is None


def test_the_hottest_field_is_above_average_even_by_chance(even):
    luck = chance_hotspot(*even, 5, RNG())
    assert luck.min() > slide_index(even[2]) + 3


def test_real_patches_beat_chance(patchy):
    assert computer_hotspot(*patchy) > chance_hotspot(*patchy, 5, RNG()).max() + 20


def test_random_fields_centre_on_the_slide_and_tighten(even):
    fm = field_map(*even)
    (one, _), (ten, crowded) = random_fields(fm, 1, 300, RNG()), random_fields(fm, 10, 100, RNG())
    assert one.mean() == pytest.approx(slide_index(even[2]), abs=1)
    assert ten.std() < one.std() / 2 and crowded == 0


def test_crowded_fields_are_reported():
    r = np.random.default_rng(0)
    fm = field_map(r.uniform(0, 700, 2000), r.uniform(0, 700, 2000), r.random(2000) < 0.2)
    assert random_fields(fm, 5, 20, RNG())[1] == 1


def test_the_winner_is_partly_lucky(even, patchy):
    assert 3 < winners_luck(*even, 5, RNG()) < 12
    assert 0 < winners_luck(*patchy, 5, RNG()) < 12


def test_strata_beat_the_same_number_of_random_fields(patchy):
    fm = field_map(*patchy)
    assert stratified_fields(fm, 300, RNG()).std() < random_fields(fm, 4, 200, RNG())[0].std()


def test_reader_hotspot_sits_between_average_and_hottest(patchy):
    fm = field_map(*patchy)
    v = reader_hotspot(fm, 200, RNG())
    assert slide_index(patchy[2]) < v.mean() <= fm.index.max()


def test_less_tissue_means_a_cooler_hotspot_but_the_same_average(patchy):
    fm = field_map(*patchy)
    hot, avg = smaller_biopsy(*patchy, fm, 0.25, 200, RNG())
    assert np.nanmax(hot) <= fm.index.max() and np.nanmean(hot) < fm.index.max() - 3
    assert np.nanmean(avg) == pytest.approx(slide_index(patchy[2]), abs=4)


def test_other_category():
    assert other_category(np.array([4.0, 10.0, 31.0, 12.0]), 10.0) == 0.5
