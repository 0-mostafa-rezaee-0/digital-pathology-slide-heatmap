"""Slide in, table of nuclei out."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .haze import haze_at, haze_map
from .nuclei import MODEL_MPP, Cells, NucleusFinder, describe
from .slide import Slide
from .stain import white_point
from .tissue import tiles_to_read, tissue_mask

OVERVIEW_MPP = 8.0
TILE_PX = 768  # at 0.5 micrometres per pixel: 384 micrometres
MARGIN_PX = 32  # extra border, so that a nucleus on a tile edge is seen whole


def slide_limits(slide: Slide, mask: np.ndarray, samples: int = 24, size: int = 256, seed: int = 0):
    """Darkest and brightest values of the slide, from small windows on tissue."""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(mask)
    px = []
    for i in rng.choice(len(ys), size=min(samples, len(ys)), replace=False):
        x = max(0.0, xs[i] * OVERVIEW_MPP - size * MODEL_MPP / 2)
        y = max(0.0, ys[i] * OVERVIEW_MPP - size * MODEL_MPP / 2)
        px.append(slide.read(x, y, size, size, MODEL_MPP).reshape(-1, 3))
    return NucleusFinder.limits(np.concatenate(px))


def score_slide(slide: Slide, finder: NucleusFinder, progress=None, resume: Path | None = None) -> tuple[Cells, dict]:
    """Find and measure every nucleus on the tissue of one slide.

    With resume, work is stored in that file every 40 tiles and picked up again
    after an interruption.
    """
    over = slide.overview(OVERVIEW_MPP)
    mask = tissue_mask(over, OVERVIEW_MPP)
    if not mask.any():
        raise ValueError(f"{slide.path.name}: no tissue found")
    grey = over.mean(axis=2)
    glass = ~mask & (np.abs(grey - np.median(grey[~mask])) < 6) if (~mask).any() else None
    white = white_point(over, glass)
    limits = slide_limits(slide, mask)
    tile_um, margin_um = TILE_PX * MODEL_MPP, MARGIN_PX * MODEL_MPP
    parts, done = [], 0
    tiles = tiles_to_read(mask, OVERVIEW_MPP, tile_um)
    if resume and resume.exists():
        before, state = load(resume)
        parts, done = [before], state["done"]
    for i, (c, r) in enumerate(tiles):
        if i < done:
            continue
        if resume and i % 40 == 0 and i > done:
            save(resume, Cells.join(parts), {"done": i})
        x0, y0 = c * tile_um, r * tile_um
        # Shrink the window to the tissue inside it: biopsies are thin.
        a, b = int(x0 / OVERVIEW_MPP), int(y0 / OVERVIEW_MPP)
        step = int(tile_um / OVERVIEW_MPP)
        ys, xs = np.nonzero(mask[b : b + step, a : a + step])
        if not len(ys):
            continue
        wx0, wx1 = x0 + xs.min() * OVERVIEW_MPP, x0 + (xs.max() + 1) * OVERVIEW_MPP
        wy0, wy1 = y0 + ys.min() * OVERVIEW_MPP, y0 + (ys.max() + 1) * OVERVIEW_MPP
        w = int((wx1 - wx0 + 2 * margin_um) / MODEL_MPP)
        h = int((wy1 - wy0 + 2 * margin_um) / MODEL_MPP)
        rgb = slide.read(wx0 - margin_um, wy0 - margin_um, w, h, MODEL_MPP)
        cells = describe(finder.label(rgb, limits), rgb, white)
        cells.x += np.float32(wx0 - margin_um)
        cells.y += np.float32(wy0 - margin_um)
        # Each nucleus belongs to the one tile that holds its centre.
        parts.append(cells.take((cells.x >= wx0) & (cells.x < wx1) & (cells.y >= wy0) & (cells.y < wy1)))
        if progress:
            progress(i + 1, len(tiles))
    cells = Cells.join(parts)
    cells.haze = haze_at(haze_map(slide, mask, OVERVIEW_MPP, white), cells.x, cells.y)
    if resume:
        resume.unlink(missing_ok=True)
    info = {
        "width_um": slide.width_um,
        "height_um": slide.height_um,
        "mpp": slide.mpp,
        "tissue_mm2": round(float(mask.sum() * (OVERVIEW_MPP / 1000) ** 2), 2),
        "white": [round(float(v), 1) for v in white],
        "tiles": len(tiles),
        "nuclei": len(cells),
    }
    return cells, info


def save(path: str | Path, cells: Cells, info: dict) -> None:
    """Written under another name first, so a stop halfway never leaves a broken file behind."""
    path = Path(path)
    part = path.with_name(path.name + ".tmp")
    with open(part, "wb") as f:
        np.savez_compressed(f, info=json.dumps(info), **vars(cells))
    part.replace(path)


def load(path: str | Path) -> tuple[Cells, dict]:
    z = np.load(path)
    return Cells(**{k: z[k] for k in z.files if k != "info"}), json.loads(str(z["info"]))
