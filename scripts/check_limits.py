"""Do the brightness limits given to InstanSeg change the score on the slides themselves?

On the labelled tiles a higher dark limit finds more pale nuclei. The slides have
no labels, so here the two settings are only compared with each other, on three
small windows of cell-rich tissue per slide.

    python scripts/check_limits.py        # about 5 minutes on one core
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from slidemap.counter import is_positive, is_tumour_like  # noqa: E402
from slidemap.nuclei import MODEL_MPP, NucleusFinder, describe  # noqa: E402
from slidemap.pipeline import OVERVIEW_MPP, slide_limits  # noqa: E402
from slidemap.slide import Slide  # noqa: E402
from slidemap.stain import optical_density, unmix, white_point  # noqa: E402
from slidemap.tissue import tissue_mask  # noqa: E402

SIZE, WINDOWS, FLOOR = 256, 3, 0.45


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slides", type=Path, default=ROOT / "data/slides")
    ap.add_argument("--cells", type=Path, default=ROOT / "data/cells")
    ap.add_argument("--model", type=Path, default=ROOT / "data/model/instanseg.pt")
    a = ap.parse_args()
    finder, rows = NucleusFinder(a.model, threads=1), []
    for f in sorted(a.cells.glob("*.npz")):
        if f.name.endswith(".part.npz"):
            continue
        s = Slide(a.slides / f"{f.stem}.svs")
        over = s.overview(OVERVIEW_MPP)
        mask = tissue_mask(over, OVERVIEW_MPP)
        white, limits = white_point(over, ~mask), slide_limits(s, mask)
        blue = ndi.uniform_filter(np.where(mask, unmix(optical_density(over, white))[0], 0), 25)
        ys, xs = np.nonzero(mask & (blue > np.quantile(blue[mask], 0.7)))
        got = {"as_used": np.zeros(4, int), "raised_dark_limit": np.zeros(4, int)}
        for i in np.random.default_rng(5).integers(len(ys), size=WINDOWS):
            half = SIZE * MODEL_MPP / 2
            rgb = s.read(xs[i] * OVERVIEW_MPP - half, ys[i] * OVERVIEW_MPP - half, SIZE, SIZE, MODEL_MPP)
            for name, lim in (("as_used", limits), ("raised_dark_limit", (limits[1] * FLOOR, limits[1]))):
                c = describe(finder.label(rgb, lim), rgb, white)
                p, t = is_positive(c), is_tumour_like(c)
                got[name] += np.array([len(c), p.sum(), t.sum(), (p & t).sum()])
        s.close()
        rows.append({"slide": f.stem} | {k: dict(zip(("nuclei", "brown", "tumour_like", "tumour_like_brown"), v.tolist())) for k, v in got.items()})
    total = {k: {q: sum(r[k][q] for r in rows) for q in rows[0][k]} for k in ("as_used", "raised_dark_limit")}
    for t in total.values():
        t["index_all"] = round(100 * t["brown"] / t["nuclei"], 1)
        t["index_tumour_like"] = round(100 * t["tumour_like_brown"] / max(1, t["tumour_like"]), 1)
    (ROOT / "results/limits_check.json").write_text(json.dumps({"windows_per_slide": WINDOWS, "window_um": SIZE * MODEL_MPP, "total": total, "slides": rows}, indent=1) + "\n")
    print(json.dumps(total, indent=1))


if __name__ == "__main__":
    main()
