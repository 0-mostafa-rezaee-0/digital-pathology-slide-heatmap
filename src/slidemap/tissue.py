"""Find the tissue on the glass, so that empty glass costs no computing time."""

from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi


def tissue_mask(rgb: np.ndarray, mpp: float, min_area_mm2: float = 0.05) -> np.ndarray:
    """True where there is tissue, from a coarse picture of the whole slide.

    Glass is flat and tissue has texture, whatever the background tint. A pixel
    counts as tissue when it is darker than the glass around it and lies in a
    textured neighbourhood. Specks smaller than min_area_mm2 are dropped.
    """
    grey = rgb.astype(np.float32).mean(axis=2)
    colour = rgb.max(axis=2).astype(np.float32) - rgb.min(axis=2)
    size = max(3, int(round(40 / mpp)) | 1)
    mean = ndi.uniform_filter(grey, size)
    std = np.sqrt(np.maximum(ndi.uniform_filter(grey * grey, size) - mean * mean, 0))
    # The most common brightness on a slide is its empty glass.
    hist = np.bincount(grey.astype(int).ravel(), minlength=256)
    glass = int(np.argmax(hist[150:]) + 150)
    base_colour = float(np.median(colour[np.abs(grey - glass) <= 2]))
    dark = ndi.gaussian_filter(grey, 1.5) < glass - 6
    tinted = np.abs(ndi.gaussian_filter(colour, 1.5) - base_colour) > 6
    mask = (dark | tinted) & (std > 3)
    r = max(1, int(round(16 / mpp)))
    mask = ndi.binary_closing(np.pad(mask, 2 * r), iterations=r)[2 * r : -2 * r, 2 * r : -2 * r]
    mask = ndi.binary_opening(mask, iterations=1)
    lab, n = ndi.label(mask)
    if n:
        area = np.bincount(lab.ravel()) * (mpp / 1000) ** 2
        area[0] = 0
        mask = (area >= min_area_mm2)[lab]
    return mask


def tiles_to_read(mask: np.ndarray, mask_mpp: float, tile_um: float, min_fraction: float = 0.01) -> list[tuple[int, int]]:
    """(column, row) of every tile that holds some tissue."""
    h, w = mask.shape
    step = tile_um / mask_mpp
    out = []
    for r in range(int(np.ceil(h / step))):
        for c in range(int(np.ceil(w / step))):
            part = mask[int(r * step) : int((r + 1) * step) + 1, int(c * step) : int((c + 1) * step) + 1]
            if part.size and part.mean() > min_fraction:
                out.append((c, r))
    return out
