"""The decisions behind every count: can this place be scored, is it brown, does it look like tumour?"""

from __future__ import annotations

import numpy as np

from .nuclei import Cells
from .tumour import probability

# Mean DAB optical density above which a nucleus is called positive.
# On labelled breast tiles (scripts/check_counter.py) every value from 0.2 to 0.5
# makes the right colour call for about 97% to 98% of nuclei, so those tiles do
# not settle it. On the slides used here nuclei start to look brown at about
# 0.25, and the Ki67 working group does not grade how strong the brown is.
# results/sampling_strict.json repeats everything at 0.375.
POSITIVE_DAB = 0.25
# Heavy brown goes black and its dyes can no longer be told apart. A nucleus this
# dark that also passes the threshold is brown, whatever surrounds it.
BLACK_OD = 1.0
# Where even the gaps between cells are this brown, pale nuclei get lost and the
# index comes out far too high. Such places are left out, as a reader would.
MAX_HAZE = 0.1


def is_positive(cells: Cells, threshold: float = POSITIVE_DAB) -> np.ndarray:
    """Brown enough by itself, and browner than the haze around it by the same amount."""
    stands_out = cells.dab - cells.haze > threshold
    return (cells.dab > threshold) & (stands_out | (cells.haem + cells.dab > BLACK_OD))


def is_tumour_like(cells: Cells, cut: float = 0.5) -> np.ndarray:
    return probability(cells.x, cells.y, cells.area, cells.ecc) > cut


def is_scorable(cells: Cells) -> np.ndarray:
    """False in places that are brown all over."""
    return cells.haze <= MAX_HAZE


def is_counted(cells: Cells) -> np.ndarray:
    """The cells behind the index: tumour-like, and in a place that can be scored."""
    return is_scorable(cells) & is_tumour_like(cells)
