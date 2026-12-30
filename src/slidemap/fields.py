"""Put microscope fields on a scored slide and turn them into one number.

Everything works on a list of cells (x, y, positive or not). A field is a
circle. "Every possible field" means a circle on every point of a 50 micrometre
grid.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

FIELD_RADIUS_UM = 250.0  # about 0.2 mm2, close to one high-power microscope field
MIN_CELLS = 100
MIN_TISSUE = 0.5  # share of a field that must be tissue
BOX_UM = 50.0


@dataclass
class FieldMap:
    """Every candidate field on a slide: where it is, how many cells, how many positive."""

    x: np.ndarray
    y: np.ndarray
    n: np.ndarray
    k: np.ndarray
    radius: float

    @property
    def index(self) -> np.ndarray:
        return 100.0 * self.k / self.n

    def __len__(self) -> int:
        return len(self.x)


def field_map(x, y, positive, radius: float = FIELD_RADIUS_UM, step: float = 50.0,
              min_cells: int = MIN_CELLS, offset: tuple[float, float] = (0.0, 0.0),
              tissue: tuple | None = None, min_tissue: float = MIN_TISSUE) -> FieldMap:
    """Score a circle centred on every point of a square grid.

    Grid points sit at offset + (i + 0.5) * step. Points whose circle holds
    fewer than min_cells cells are dropped, as a reader would move on too. So
    are fields that are more than half glass. Tissue means a 50 micrometre box
    with any nucleus in it: pass the positions of all nuclei as tissue, or the
    counted cells stand in for them.
    """
    xy = np.c_[np.asarray(x, float), np.asarray(y, float)]
    p = np.asarray(positive, bool)
    if len(xy) == 0:
        e = np.empty(0)
        return FieldMap(e, e, e, e, radius)
    lo = np.floor((xy.min(0) - radius - offset) / step).astype(int)
    hi = np.ceil((xy.max(0) + radius - offset) / step).astype(int)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    centres = (np.c_[gx.ravel(), gy.ravel()] + 0.5) * step + np.asarray(offset, float)
    around = xy if tissue is None else np.c_[np.asarray(tissue[0], float), np.asarray(tissue[1], float)]
    boxes = (np.unique(np.floor(around / BOX_UM), axis=0) + 0.5) * BOX_UM
    share = cKDTree(boxes).query_ball_point(centres, radius, return_length=True) * BOX_UM**2 / (np.pi * radius**2)
    centres = centres[share >= min_tissue]
    n = cKDTree(xy).query_ball_point(centres, radius, return_length=True)
    ok = n >= max(1, min_cells)
    centres, n = centres[ok], n[ok].astype(float)
    k = np.zeros(len(n))
    if p.any() and len(n):
        k = cKDTree(xy[p]).query_ball_point(centres, radius, return_length=True).astype(float)
    return FieldMap(centres[:, 0], centres[:, 1], n, k, radius)


def slide_index(positive) -> float:
    """Share of all counted cells that are positive, in percent."""
    p = np.asarray(positive, bool)
    return 100.0 * float(p.mean()) if len(p) else float("nan")


def hottest(fm: FieldMap) -> int:
    """Position of the field with the highest index."""
    return int(np.argmax(fm.index))


def pick_apart(fm: FieldMap, k: int, rng: np.random.Generator, tries: int = 60,
               allowed: np.ndarray | None = None) -> np.ndarray:
    """k random fields that do not overlap when the tissue is large enough.

    A reader does not look at the same spot twice. On a small biopsy k separate
    fields may not fit; then the closest pick is allowed to overlap.
    """
    pool = np.arange(len(fm)) if allowed is None else np.flatnonzero(allowed)
    chosen = [int(rng.choice(pool))]
    gap = (2 * fm.radius) ** 2
    while len(chosen) < k:
        c = rng.choice(pool, size=min(tries, len(pool)), replace=False)
        d = np.min([(fm.x[c] - fm.x[j]) ** 2 + (fm.y[c] - fm.y[j]) ** 2 for j in chosen], axis=0)
        free = np.flatnonzero(d >= gap)
        chosen.append(int(c[free[0]] if len(free) else c[int(np.argmax(d))]))
    return np.array(chosen)


def strata(fm: FieldMap, groups: int = 4) -> np.ndarray:
    """Split the fields into equal parts from coldest to hottest."""
    order = np.argsort(np.argsort(fm.index, kind="stable"), kind="stable")
    return (order * groups // max(len(fm), 1)).astype(int)


def category(index, low: float = 5.0, high: float = 30.0):
    """0: 5% or less, 1: between, 2: 30% or more (the cut-offs named by the Ki67 working group)."""
    v = np.asarray(index, float)
    return np.where(v <= low, 0, np.where(v >= high, 2, 1))


def wilson(k: float, n: float, z: float = 1.959964) -> tuple[float, float]:
    """95% interval for a percentage, if every cell were an independent draw."""
    if n <= 0:
        return 0.0, 100.0
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, 100 * (mid - half)), min(100.0, 100 * (mid + half))


def between_fields_interval(k, n) -> tuple[float, float]:
    """95% interval that treats each field, not each cell, as one observation.

    The score is positives over cells, pooled. Its error is read from how much
    the fields disagree with each other (the usual ratio estimator). Fields can
    agree by luck, above all when nearly nothing is brown, so the interval is
    never narrower than the one that trusts every cell.
    """
    k, n = np.asarray(k, float), np.asarray(n, float)
    m = len(k)
    if m < 2:
        return 0.0, 100.0
    p = k.sum() / n.sum()
    res = k - p * n
    se = np.sqrt(m / (m - 1) * np.sum(res**2)) / n.sum()
    from scipy.stats import t

    h = float(t.ppf(0.975, m - 1)) * se
    lo, hi = wilson(k.sum(), n.sum())
    return max(0.0, min(lo, 100 * (p - h))), min(100.0, max(hi, 100 * (p + h)))
