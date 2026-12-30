"""Read regions of a whole-slide image at a chosen physical resolution.

A slide file stores the same picture several times, from full size down to a
thumbnail (a "pyramid"). Reading at 0.5 micrometres per pixel means taking the
closest finer level and shrinking it a little.

Slide files can also carry a photo of the glass label, which may show a name or
a case number. Nothing in this package opens it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


class Slide:
    """A slide opened with OpenSlide. Coordinates are micrometres from the top left."""

    def __init__(self, path: str | Path, mpp: float | None = None):
        import openslide

        self.path = Path(path)
        self._s = openslide.OpenSlide(str(path))
        p = self._s.properties
        found = p.get("openslide.mpp-x")
        if mpp is None and not found:
            raise ValueError(f"{self.path.name}: no pixel size in the file, pass mpp=")
        self.mpp = float(mpp if mpp is not None else found)
        self.width_px, self.height_px = self._s.dimensions
        self.width_um = self.width_px * self.mpp
        self.height_um = self.height_px * self.mpp

    def read(self, x_um: float, y_um: float, w_px: int, h_px: int, out_mpp: float,
             empty: tuple[int, int, int] = (255, 255, 255)) -> np.ndarray:
        """RGB array of shape (h_px, w_px, 3) whose top left corner is (x_um, y_um)."""
        factor = out_mpp / self.mpp
        level = self._s.get_best_level_for_downsample(factor * 1.01)
        down = self._s.level_downsamples[level]
        w = max(1, round(w_px * factor / down))
        h = max(1, round(h_px * factor / down))
        img = self._s.read_region((round(x_um / self.mpp), round(y_um / self.mpp)), level, (w, h))
        # Areas the scanner skipped, or beyond the slide, are transparent: paint them as empty glass.
        flat = Image.new("RGB", img.size, empty)
        flat.paste(img, mask=img.getchannel("A"))
        if flat.size != (w_px, h_px):
            flat = flat.resize((w_px, h_px), Image.Resampling.BOX if factor > down else Image.Resampling.BILINEAR)
        return np.asarray(flat)

    def overview(self, out_mpp: float = 8.0, max_strip: int = 1024) -> np.ndarray:
        """The whole slide at a coarse resolution, read in strips to save memory."""
        w = int(self.width_um / out_mpp)
        h = int(self.height_um / out_mpp)
        out = np.empty((h, w, 3), np.uint8)
        for y in range(0, h, max_strip):
            n = min(max_strip, h - y)
            out[y : y + n] = self.read(0, y * out_mpp, w, n, out_mpp)
        return out

    def close(self) -> None:
        self._s.close()
