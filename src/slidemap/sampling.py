"""Repeat a reader's choice of region many times and see how the score moves.

The reference is always the same counter applied to the whole slide. So these
functions measure the effect of the region choice alone. They say nothing about
whether the counter itself is right.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from .fields import (FIELD_RADIUS_UM, FieldMap, between_fields_interval, category, field_map,
                     hottest, pick_apart, slide_index, strata, wilson)


def random_fields(fm: FieldMap, k: int, repeats: int, rng: np.random.Generator) -> tuple[np.ndarray, float]:
    """Index from k random fields, cells pooled, repeated.

    Also returns the share of repeats in which some fields had to overlap,
    because the tissue has no room for k separate ones.
    """
    out, crowded = np.empty(repeats), 0
    for r in range(repeats):
        c = pick_apart(fm, k, rng)
        out[r] = 100 * fm.k[c].sum() / fm.n[c].sum()
        d = np.hypot(fm.x[c][:, None] - fm.x[c], fm.y[c][:, None] - fm.y[c])
        crowded += bool((d[np.triu_indices(k, 1)] < 2 * fm.radius - 1e-6).any())
    return out, crowded / repeats


def stratified_fields(fm: FieldMap, repeats: int, rng: np.random.Generator, groups: int = 4) -> np.ndarray:
    """One field from each quarter of the slide, coldest to hottest, averaged.

    This is the idea behind the "global" method: look at every staining level.
    Here the levels are known exactly, which no human reader enjoys.
    """
    s = strata(fm, groups)
    members = [np.flatnonzero(s == g) for g in range(groups)]
    members = [m for m in members if len(m)]
    out = np.empty(repeats)
    for r in range(repeats):
        out[r] = np.mean([fm.index[rng.choice(m)] for m in members])
    return out


def reader_hotspot(fm: FieldMap, repeats: int, rng: np.random.Generator, top: float = 0.05) -> np.ndarray:
    """Index of a random field among the hottest few percent.

    An assumption, not a measurement: a person finds a hot area at low
    magnification but not the single hottest circle.
    """
    order = np.argsort(fm.index)[::-1]
    pool = order[: max(1, int(np.ceil(top * len(fm))))]
    return fm.index[rng.choice(pool, size=repeats)]


def computer_hotspot(x, y, positive, radius: float = FIELD_RADIUS_UM, **kw) -> float:
    fm = field_map(x, y, positive, radius=radius, **kw)
    return float(fm.index[hottest(fm)]) if len(fm) else float("nan")


def chance_hotspot(x, y, positive, repeats: int, rng: np.random.Generator, **kw) -> np.ndarray:
    """Hottest field after the positive labels are dealt out at random.

    Even a perfectly even tumour has a hottest field, because small samples
    wobble. This measures that part.
    """
    p = np.asarray(positive, bool)
    return np.array([computer_hotspot(x, y, rng.permutation(p), **kw) for _ in range(repeats)])


def winners_luck(x, y, positive, repeats: int, rng: np.random.Generator, near: int = 50, **kw) -> float:
    """How far the hottest field overstates its own spot, in points.

    Picking the highest of many wobbling numbers favours those that wobbled up.
    Take each cell's chance of being brown from its 50 nearest cells, deal new
    labels with those chances, find the hottest field, and compare its index
    with the chances inside it. The chances themselves are estimates, so this is
    an estimate too.
    """
    xy, p = np.c_[np.asarray(x, float), np.asarray(y, float)], np.asarray(positive, bool)
    tree = cKDTree(xy)
    _, idx = tree.query(xy, k=min(near, len(p)))
    chance = p[idx].mean(axis=1)
    gaps = []
    for _ in range(repeats):
        fm = field_map(x, y, rng.random(len(p)) < chance, **kw)
        i = hottest(fm)
        inside = tree.query_ball_point([fm.x[i], fm.y[i]], fm.radius)
        gaps.append(fm.index[i] - 100 * chance[inside].mean())
    return float(np.mean(gaps))


def smaller_biopsy(x, y, positive, fm: FieldMap, share: float, repeats: int,
                   rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """See only the part of the slide on one side of a random straight line.

    Returns the hottest field and the average index of that part. Fields keep
    their full circles, so only the number of places to choose from shrinks.
    """
    x, y, p = np.asarray(x), np.asarray(y), np.asarray(positive, bool)
    hot, avg = [], []
    for _ in range(repeats):
        a = rng.uniform(0, 2 * np.pi)
        t = x * np.cos(a) + y * np.sin(a)
        line = np.quantile(t, share)
        seen = fm.index[fm.x * np.cos(a) + fm.y * np.sin(a) <= line]
        hot.append(seen.max() if len(seen) else np.nan)
        avg.append(slide_index(p[t <= line]))
    return np.array(hot), np.array(avg)


def coverage(x, y, positive, cells: int, spots: int, repeats: int, rng: np.random.Generator,
             method: str = "cells") -> dict:
    """How often does a 95% interval from a small count hold the slide's index?

    spots=0 scatters the cells over the slide. spots=1 takes the nearest cells
    around one random cell. More spots share the cells out equally.
    method="cells" trusts every cell as independent. method="fields" uses the
    disagreement between spots instead.
    """
    x, y, p = np.asarray(x), np.asarray(y), np.asarray(positive, bool)
    truth = slide_index(p)
    if cells > len(p):
        return {"covered": None, "width": None, "sd": None}
    tree = cKDTree(np.c_[x, y]) if spots else None
    hit, width, est = 0, [], []
    for _ in range(repeats):
        if spots == 0:
            idx = rng.choice(len(p), cells, replace=False)
            lo, hi = wilson(p[idx].sum(), cells)
            v = 100 * p[idx].mean()
        else:
            each = cells // spots
            c = rng.choice(len(p), spots, replace=False)
            _, nb = tree.query(np.c_[x[c], y[c]], k=each)
            k = p[nb.reshape(spots, each)].sum(axis=1)
            v = 100 * k.sum() / (each * spots)
            lo, hi = between_fields_interval(k, np.full(spots, each)) if method == "fields" else wilson(k.sum(), each * spots)
        hit += lo <= truth <= hi
        width.append(hi - lo)
        est.append(v)
    return {"covered": hit / repeats, "width": float(np.median(width)), "sd": float(np.std(est))}


def design_effect(sd_percent: float, index: float, cells: int) -> float:
    """How many times larger the squared error is than for independent cells."""
    q = index / 100
    even = 1e4 * q * (1 - q) / cells
    return float(sd_percent**2 / even) if even > 0 else float("nan")


def other_category(values: np.ndarray, reference: float) -> float:
    """Share of the repeats that land in another category than the whole slide."""
    return float(np.mean(category(values) != category(reference)))
