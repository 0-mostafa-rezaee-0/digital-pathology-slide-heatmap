"""Turn colours into amounts of stain.

Light passes through the tissue and each dye swallows some of it. Optical
density (OD) is the logarithm of how much was swallowed, and it adds up: twice
the dye gives twice the OD. That makes brown and blue separable.
"""

from __future__ import annotations

import numpy as np

# Ruifrok and Johnston (2001) directions for haematoxylin (blue) and DAB (brown).
HAEMATOXYLIN = np.array([0.650, 0.704, 0.286])
DAB = np.array([0.268, 0.570, 0.776])


def white_point(rgb: np.ndarray, glass: np.ndarray | None = None) -> np.ndarray:
    """Colour of empty glass, one value per channel."""
    px = rgb[glass] if glass is not None and glass.sum() > 100 else rgb.reshape(-1, 3)
    if glass is not None and glass.sum() > 100:
        return np.clip(np.median(px, axis=0), 150, 255).astype(float)
    return np.clip(np.percentile(px, 99, axis=0), 150, 255).astype(float)


def optical_density(rgb: np.ndarray, white: np.ndarray) -> np.ndarray:
    x = np.clip(rgb.astype(np.float32), 1, None)
    return np.clip(-np.log10(x / np.asarray(white, np.float32)), 0, None)


def unmix(od: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Haematoxylin and DAB amounts from OD, with the third axis taking the rest."""
    h = HAEMATOXYLIN / np.linalg.norm(HAEMATOXYLIN)
    d = DAB / np.linalg.norm(DAB)
    r = np.cross(h, d)
    m = np.linalg.inv(np.stack([h, d, r / np.linalg.norm(r)])).astype(np.float32)
    c = od @ m
    return c[..., 0], c[..., 1]
