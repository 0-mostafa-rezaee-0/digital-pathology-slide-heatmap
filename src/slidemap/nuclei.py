"""Find nuclei with InstanSeg and describe each one.

InstanSeg (Goldsborough et al., 2024, Apache 2.0) is a small published network.
Its brightfield model expects 0.5 micrometres per pixel. We use it as it is.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np

from .stain import optical_density, unmix

MODEL_MPP = 0.5


@dataclass
class Cells:
    """One entry per nucleus. Positions in micrometres, areas in square micrometres."""

    x: np.ndarray
    y: np.ndarray
    area: np.ndarray
    ecc: np.ndarray  # 0 is a circle, close to 1 is a thin line
    angle: np.ndarray  # direction of the long axis, radians
    haem: np.ndarray  # mean haematoxylin OD
    dab: np.ndarray  # mean DAB OD
    haze: np.ndarray  # DAB OD between the cells around it, see haze.py. 0 until measured

    def __len__(self) -> int:
        return len(self.x)

    def take(self, idx) -> "Cells":
        return Cells(**{f.name: getattr(self, f.name)[idx] for f in fields(self)})

    @staticmethod
    def join(parts: list["Cells"]) -> "Cells":
        if not parts:
            return Cells(**{f.name: np.empty(0, np.float32) for f in fields(Cells)})
        return Cells(**{f.name: np.concatenate([getattr(p, f.name) for p in parts]) for f in fields(Cells)})


def describe(labels: np.ndarray, rgb: np.ndarray, white: np.ndarray, mpp: float = MODEL_MPP) -> Cells:
    """Measure every labelled nucleus with plain sums, so a tile takes milliseconds."""
    lab = labels.ravel().astype(np.int64)
    keep = lab > 0
    if not keep.any():
        return Cells.join([])
    _, inv = np.unique(lab[keep], return_inverse=True)
    n = inv.max() + 1
    yy, xx = np.divmod(np.flatnonzero(keep), labels.shape[1])
    s = lambda w: np.bincount(inv, weights=w, minlength=n)
    a = np.bincount(inv, minlength=n).astype(float)
    cx, cy = s(xx) / a, s(yy) / a
    # Second moments give the best fitting ellipse. 1/12 is the spread inside one pixel.
    dx, dy = xx - cx[inv], yy - cy[inv]
    sxx, syy, sxy = s(dx * dx) / a + 1 / 12, s(dy * dy) / a + 1 / 12, s(dx * dy) / a
    root = np.sqrt(((sxx - syy) / 2) ** 2 + sxy**2)
    big, small = (sxx + syy) / 2 + root, np.maximum((sxx + syy) / 2 - root, 1e-6)
    od = optical_density(rgb.reshape(-1, 3)[keep], white)
    haem, dab = unmix(od)
    f = np.float32
    return Cells(
        x=((cx + 0.5) * mpp).astype(f),
        y=((cy + 0.5) * mpp).astype(f),
        area=(a * mpp * mpp).astype(f),
        ecc=np.sqrt(1 - small / big).astype(f),
        angle=(0.5 * np.arctan2(2 * sxy, sxx - syy)).astype(f),
        haem=(s(haem) / a).astype(f),
        dab=(s(dab) / a).astype(f),
        haze=np.zeros(n, f),
    )


class NucleusFinder:
    """InstanSeg with one fixed brightness scale per slide.

    The model's own recipe stretches every image between its darkest and
    brightest pixel. On a nearly empty tile that turns dust into nuclei, so the
    two limits are taken once from the whole slide and used for all its tiles.
    """

    def __init__(self, model_path: str, threads: int | None = None):
        import torch

        self.torch = torch
        if threads:
            torch.set_num_threads(threads)
        self.model = torch.jit.load(str(model_path), map_location="cpu").eval()
        self.model = torch.jit.freeze(self.model.to(memory_format=torch.channels_last))

    @staticmethod
    def limits(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        px = rgb.reshape(-1, 3)
        return np.percentile(px, 0.1, axis=0), np.percentile(px, 99.9, axis=0)

    def label(self, rgb: np.ndarray, limits: tuple[np.ndarray, np.ndarray] | None = None) -> np.ndarray:
        lo, hi = limits if limits is not None else self.limits(rgb)
        x = (rgb.astype(np.float32) - lo) / np.maximum(hi - lo, 1e-6)
        t = self.torch.from_numpy(np.ascontiguousarray(x.astype(np.float32).transpose(2, 0, 1)[None]))
        t = t.contiguous(memory_format=self.torch.channels_last)
        with self.torch.inference_mode():
            out = self.model(t)
        return out[0, 0].numpy().astype(np.int32)
