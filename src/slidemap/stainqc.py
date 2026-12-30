"""Is the brown on this slide inside the nuclei, where Ki-67 belongs?

Ki-67 sits in the nucleus. When most of the brown lies elsewhere (in cell
bodies, in gland lumens, along a fold), a nuclear index is not worth reporting.
"""

from __future__ import annotations

import numpy as np

from .counter import POSITIVE_DAB, is_positive
from .nuclei import Cells
from .slide import Slide
from .stain import optical_density, unmix

READ_MPP = 1.0


def brown_area_um2(slide: Slide, mask: np.ndarray, mask_mpp: float, white, threshold: float = POSITIVE_DAB,
                   tile_px: int = 1024) -> float:
    """Tissue area whose DAB is above the threshold for a positive nucleus."""
    total = 0
    step = int(tile_px * READ_MPP / mask_mpp)
    for r in range(0, mask.shape[0], step):
        for c in range(0, mask.shape[1], step):
            part = mask[r : r + step, c : c + step]
            if not part.any():
                continue
            rgb = slide.read(c * mask_mpp, r * mask_mpp, tile_px, tile_px, READ_MPP)
            _, dab = unmix(optical_density(rgb, white))
            k = int(mask_mpp / READ_MPP)
            on = np.kron(part, np.ones((k, k), bool))
            h, w = min(on.shape[0], tile_px), min(on.shape[1], tile_px)
            total += int(((dab[:h, :w] > threshold) & on[:h, :w]).sum())
    return total * READ_MPP**2


def nuclear_share(cells: Cells, brown_um2: float, threshold: float = POSITIVE_DAB) -> float:
    """Share of the brown area that is covered by positive nuclei, at most 1."""
    inside = float(cells.area[is_positive(cells, threshold)].sum())
    return min(1.0, inside / brown_um2) if brown_um2 > 0 else 1.0
