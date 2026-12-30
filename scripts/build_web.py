"""Make the small files the web demo needs, from the slides and the results.

    python scripts/build_web.py --pick bau-09a bau-45 bau-05

For each picked slide: a picture pyramid of 512 pixel WebP tiles (tissue only)
and one packed file with every nucleus. The label photo inside the slide file is
never opened.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from slidemap.counter import is_counted, is_positive, is_scorable  # noqa: E402
from slidemap.pipeline import OVERVIEW_MPP, load  # noqa: E402
from slidemap.slide import Slide  # noqa: E402
from slidemap.tissue import tissue_mask  # noqa: E402

TILE = 512
FINEST = 0.5  # micrometres per pixel


def pack(x, y, positive, counted, scorable) -> bytes:
    """5 bytes a cell: x and y in half micrometres (16 bit each), then flags."""
    out = np.zeros(len(x), dtype=[("x", "<u2"), ("y", "<u2"), ("f", "u1")])
    if len(x) and max(np.max(x), np.max(y)) * 2 > 65535:
        raise ValueError("the slide is too large for this file format")
    out["x"] = np.clip(np.round(np.asarray(x) * 2), 0, 65535)
    out["y"] = np.clip(np.round(np.asarray(y) * 2), 0, 65535)
    out["f"] = np.asarray(positive, bool) + 2 * np.asarray(counted, bool).astype(int) + 4 * np.asarray(scorable, bool).astype(int)
    return out.tobytes()


def pyramid(slide: Slide, folder: Path, quality: int) -> tuple[list[dict], list[float], str]:
    over = slide.overview(OVERVIEW_MPP)
    mask = tissue_mask(over, OVERVIEW_MPP)
    empty = tuple(int(v) for v in np.median(over[~mask], axis=0))
    glass = "#%02x%02x%02x" % empty
    ys, xs = np.nonzero(mask)
    pad = 200
    box = [max(0.0, xs.min() * OVERVIEW_MPP - pad), max(0.0, ys.min() * OVERVIEW_MPP - pad),
           min(slide.width_um, xs.max() * OVERVIEW_MPP + pad), min(slide.height_um, ys.max() * OVERVIEW_MPP + pad)]
    levels, z = [], 0
    while True:
        mpp = FINEST * 2**z
        span = TILE * mpp
        cols, rows = int(np.ceil(slide.width_um / span)), int(np.ceil(slide.height_um / span))
        names = []
        for r in range(rows):
            for c in range(cols):
                s = span / OVERVIEW_MPP
                part = mask[int(r * s) : int(np.ceil((r + 1) * s)), int(c * s) : int(np.ceil((c + 1) * s))]
                if not part.any():
                    continue
                target = folder / str(z) / f"{c}_{r}.webp"
                target.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(slide.read(c * span, r * span, TILE, TILE, mpp, empty)).save(target, quality=quality, method=6)
                names.append(f"{c}_{r}")
        levels.append({"mpp": mpp, "cols": cols, "rows": rows, "tiles": names})
        if len(names) <= 4 or z >= 6:
            return levels, [round(float(v)) for v in box], glass
        z += 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pick", nargs="+", required=True)
    ap.add_argument("--slides", type=Path, default=ROOT / "data/slides")
    ap.add_argument("--cells", type=Path, default=ROOT / "data/cells")
    ap.add_argument("--quality", type=int, default=60)
    a = ap.parse_args()
    results = {r["slide"]: r for r in json.loads((ROOT / "results/sampling.json").read_text())["slides"]}
    web, meta = ROOT / "web/data", []
    for i, name in enumerate(a.pick):
        folder = web / name
        cells, info = load(a.cells / f"{name}.npz")
        slide = Slide(a.slides / f"{name}.svs")
        if folder.exists():  # only once the new inputs are known to be there
            shutil.rmtree(folder)
        levels, box, glass = pyramid(slide, folder, a.quality)
        (folder / "cells.bin").write_bytes(pack(cells.x, cells.y, is_positive(cells), is_counted(cells), is_scorable(cells)))
        r = results[name]
        meta.append({"id": name, "name": f"Biopsy {'ABCDEFGH'[i]}", "box": box, "glass": glass, "levels": levels,
                     "index": r["index"], "hottest": r["hottest"],
                     "note": f"Needle biopsy of the breast, {info['tissue_mm2']:.0f} mm² of tissue, {len(cells):,} nuclei found, "
                             f"{r['counted']:,} of them tumour-like. Slide {name} in this project's lists. CC BY 4.0, Naghshineh Kani and others."})
        slide.close()
        print(name, f"{sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()) / 1e6:.1f} MB")
    (web / "slides.json").write_text(json.dumps({"slides": meta}, separators=(",", ":"), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
