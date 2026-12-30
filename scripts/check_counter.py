"""Check the counter on breast tiles where every nucleus has a label.

BC-DeepLIIF holds 41 breast Ki-67 tiles with labelled nuclei (plus turned and
zoomed copies, which are left out here). Two things are checked: how many nuclei
are found, and whether the brown ones are called brown. Every threshold is tried
on the 35 training tiles; the one in use (see counter.py) is then reported on
the 6 validation tiles too.

This is a check of the parts, not of the pipeline on whole slides. The tiles
come without a pixel size, so each one is resized until its labelled nuclei are
about 7.5 micrometres wide, and the brightness limits come from the tile itself
and not from a slide. "raised_dark_limit" shows how much those limits matter.

    python scripts/check_counter.py       # about 5 minutes on one core

Writes results/counter_check.json.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from slidemap.counter import POSITIVE_DAB  # noqa: E402
from slidemap.nuclei import NucleusFinder, describe  # noqa: E402
from slidemap.stain import white_point  # noqa: E402
from slidemap.tumour import probability  # noqa: E402

THRESHOLDS = np.round(np.arange(0.05, 0.651, 0.025), 3)
REACH_PX = 8  # a found nucleus matches a label closer than 4 micrometres


def labels_of(mask: np.ndarray) -> np.ndarray:
    """x, y, positive, area for each labelled nucleus. Red is positive, blue negative, green the outline."""
    m = mask.astype(int)
    rows = []
    for channel, positive in ((0, 1), (2, 0)):
        lab, n = ndi.label((m[..., channel] > 120) & (m[..., 1] < 120))
        area = np.bincount(lab.ravel(), minlength=n + 1)
        for i, (cy, cx) in enumerate(ndi.center_of_mass(lab > 0, lab, range(1, n + 1)), start=1):
            if area[i] >= 20:
                rows.append((cx + 0.5, cy + 0.5, positive, area[i]))
    return np.array(rows, float)


def tiles(folder: Path):
    import pyarrow.parquet as pq

    for path in sorted(folder.glob("bc_*.parquet")):
        part = "validation" if "validation" in path.name else "train"
        for batch in pq.ParquetFile(path).iter_batches(16, columns=["sample_id", "ihc", "seg_mask"]):
            for r in batch.to_pylist():
                if re.search(r"_\d+$", r["sample_id"]):
                    continue  # a turned or zoomed copy
                yield part, r["sample_id"], Image.open(io.BytesIO(r["ihc"]["bytes"])).convert("RGB"), labels_of(
                    np.asarray(Image.open(io.BytesIO(r["seg_mask"]["bytes"])).convert("RGB")))


def measure(im: Image.Image, truth: np.ndarray, finder: NucleusFinder, floor: float | None = None) -> dict:
    width = np.median(2 * np.sqrt(truth[:, 3] / np.pi)) + 3  # the outline adds a few pixels
    scale = float(np.clip(15 / width, 0.35, 1))
    n = round(im.width * scale)
    rgb = np.asarray(im.resize((n, n), Image.Resampling.BOX))
    limits = finder.limits(rgb)
    if floor is not None:
        limits = (limits[1] * floor, limits[1])
    c = describe(finder.label(rgb, limits), rgb, white_point(rgb))
    d = np.hypot(truth[:, 0][:, None] * scale - c.x / 0.5, truth[:, 1][:, None] * scale - c.y / 0.5)
    a, b = linear_sum_assignment(np.where(d < REACH_PX, d, 1e3))
    ok = d[a, b] < REACH_PX
    return {"truth": truth[:, 2] > 0, "dab": c.dab, "pair_truth": truth[a[ok], 2] > 0, "pair_dab": c.dab[b[ok]],
            "tumour": probability(c.x, c.y, c.area, c.ecc)[b[ok]] > 0.5}


def summary(rows: list[dict], t: float) -> dict:
    cat = lambda k: np.concatenate([r[k] for r in rows])
    found, real, hit = len(cat("dab")), len(cat("truth")), len(cat("pair_dab"))
    err = np.array([100 * ((r["dab"] > t).mean() - r["truth"].mean()) for r in rows])
    y, keep = cat("pair_truth"), cat("tumour")
    return {"tiles": len(rows), "labelled_nuclei": real, "found_nuclei": found,
            "precision": round(hit / found, 3), "recall": round(hit / real, 3), "f1": round(2 * hit / (found + real), 3),
            "recall_brown": round(float(y.sum() / cat("truth").sum()), 3), "recall_blue": round(float((~y).sum() / (~cat("truth")).sum()), 3),
            "colour_call_right": round(float(((cat("pair_dab") > t) == y).mean()), 3),
            "index_error_mean": round(float(err.mean()), 1), "index_error_typical": round(float(np.median(np.abs(err))), 1),
            "index_error_average_size": round(float(np.abs(err).mean()), 1), "index_error_worst": round(float(np.abs(err).max()), 1),
            "shape_filter_keeps": {"positive": round(float(keep[y].mean()), 3), "negative": round(float(keep[~y].mean()), 3)}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiles", type=Path, default=ROOT / "data/bc")
    ap.add_argument("--model", type=Path, default=ROOT / "data/model/instanseg.pt")
    a = ap.parse_args()
    finder = NucleusFinder(a.model, threads=1)
    data = [(p, im, t) for p, _, im, t in tiles(a.tiles)]
    out = {}
    for name, floor in (("tile_limits", None), ("raised_dark_limit", 0.45)):
        rows = [(p, measure(im, t, finder, floor)) for p, im, t in data]
        train, val = [r for p, r in rows if p == "train"], [r for p, r in rows if p == "validation"]
        dab, y = np.concatenate([r["pair_dab"] for r in train]), np.concatenate([r["pair_truth"] for r in train])
        right = [float(((dab > t) == y).mean()) for t in THRESHOLDS]
        out[name] = {"best_threshold_on_train": float(THRESHOLDS[int(np.argmax(right))]),
                     "colour_call_right_by_threshold": dict(zip(map(str, THRESHOLDS), np.round(right, 3).tolist())),
                     "train": summary(train, POSITIVE_DAB), "validation": summary(val, POSITIVE_DAB)}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/counter_check.json").write_text(json.dumps({"threshold_used": POSITIVE_DAB, **out}, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
