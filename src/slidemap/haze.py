"""Measure the brown haze between the cells.

Some areas of a slide are brown all over: the stain stuck where it should not,
or cell bodies took it up. A pale nucleus under such a haze looks brown to a
simple threshold, and the haze then shows up as a false hotspot. So for every 50
micrometre box we note how brown its clearer parts are, and a nucleus has to
stand out from that.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from .slide import Slide
from .stain import optical_density, unmix

READ_MPP = 2.0
BOX_UM = 48.0  # a whole number of 8 micrometre mask pixels
CLEAR = 30  # percentile of the box taken as "between the nuclei"


def haze_map(slide: Slide, mask: np.ndarray, mask_mpp: float, white) -> np.ndarray:
    """One DAB value per box: the 30th percentile over its tissue."""
    rows, cols = (int(np.ceil(s * mask_mpp / BOX_UM)) for s in mask.shape)
    out = np.full((rows, cols), np.nan)
    px, k, m = int(BOX_UM / READ_MPP), int(mask_mpp / READ_MPP), int(BOX_UM / mask_mpp)
    group = 20  # boxes read together
    for r in range(0, rows, group):
        for c in range(0, cols, group):
            part = mask[r * m : (r + group) * m, c * m : (c + group) * m]
            if not part.any():
                continue
            size = group * px
            rgb = slide.read(c * BOX_UM, r * BOX_UM, size, size, READ_MPP)
            _, dab = unmix(optical_density(rgb, white))
            on = np.zeros((size, size), bool)
            grown = np.kron(part, np.ones((k, k), bool))
            on[: grown.shape[0], : grown.shape[1]] = grown
            boxes = np.where(on, dab, np.nan).reshape(group, px, group, px).swapaxes(1, 2).reshape(group, group, -1)
            enough = np.isfinite(boxes).mean(axis=2) > 0.2
            value = np.full((group, group), np.nan)
            value[enough] = np.nanpercentile(boxes[enough], CLEAR, axis=1)
            out[r : r + group, c : c + group] = value[: rows - r, : cols - c]
    return out


def haze_at(grid: np.ndarray, x, y) -> np.ndarray:
    """Haze at each position, blended between boxes. Boxes without a value borrow the nearest one."""
    if not np.isfinite(grid).any():
        return np.zeros(len(x), np.float32)
    near = ndi.distance_transform_edt(~np.isfinite(grid), return_distances=False, return_indices=True)
    full = grid[tuple(near)]
    at = np.stack([np.asarray(y, float) / BOX_UM - 0.5, np.asarray(x, float) / BOX_UM - 0.5])
    return np.maximum(ndi.map_coordinates(full, at, order=1, mode="nearest"), 0).astype(np.float32)
