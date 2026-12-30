"""Learn the tumour shape filter on NuCLS and test it on slides it never saw.

NuCLS is breast cancer tissue in the usual pink and blue stain, where people
named each nucleus. InstanSeg outlines the nuclei, each outline takes the name
of the label it falls in, and a logistic regression learns "tumour or not" from
shape alone. Slides of the official first fold are kept for testing.

    python scripts/fit_tumour.py          # about 20 minutes on one core

Writes src/slidemap/tumour_weights.json and results/tumour_filter.json.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from slidemap.nuclei import MODEL_MPP, NucleusFinder, describe  # noqa: E402
from slidemap.tumour import NAMES, WEIGHTS, features  # noqa: E402

NUCLS_MPP = 0.2
USED = ["tumor_any", "nonTIL_stromal", "sTIL", "other_nucleus"]
WORDS = {"tumor_any": "tumour", "nonTIL_stromal": "fibroblasts and other stroma", "sTIL": "lymphocytes and plasma cells",
         "other_nucleus": "other"}


def read_nucls(folder: Path, finder: NucleusFinder):
    """One row per outlined nucleus: field, slide, fold, label, features."""
    import pyarrow.parquet as pq

    csv.field_size_limit(10**9)
    meta, feats, field = [], [], 0
    for path in sorted(folder.glob("*.parquet")):
        for batch in pq.ParquetFile(path).iter_batches(32, columns=["image", "slide_name", "fold_1", "annotations_csv"]):
            for r in batch.to_pylist():
                field += 1
                im = Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB")
                size = [max(32, round(v * NUCLS_MPP / MODEL_MPP)) for v in im.size]
                rgb = np.asarray(im.resize(size, Image.Resampling.BOX))
                c = describe(finder.label(rgb), rgb, np.array([240.0, 240.0, 240.0]))
                ann = list(csv.DictReader(io.StringIO(r["annotations_csv"])))
                if not len(c) or not ann:
                    continue
                box = np.array([[float(a[k]) for k in ("xmin", "xmax", "ymin", "ymax")] for a in ann]) * NUCLS_MPP
                ax, ay = box[:, :2].mean(1), box[:, 2:].mean(1)
                f = features(c.x, c.y, c.area, c.ecc)
                for i in range(len(c)):
                    j = int(np.hypot(ax - c.x[i], ay - c.y[i]).argmin())
                    inside = box[j, 0] <= c.x[i] <= box[j, 1] and box[j, 2] <= c.y[i] <= box[j, 3]
                    if inside and ann[j]["super_classification"] in USED:
                        meta.append((field, r["slide_name"], r["fold_1"], ann[j]["super_classification"]))
                        feats.append(f[i])
    return np.array(meta), np.array(feats)


def logistic(x, y, ridge: float = 1e-3, rounds: int = 30) -> np.ndarray:
    a = np.c_[x, np.ones(len(x))]
    w = np.zeros(a.shape[1])
    for _ in range(rounds):
        p = 1 / (1 + np.exp(-a @ w))
        grad = a.T @ (p - y) / len(y) + ridge * np.r_[w[:-1], 0]
        w -= np.linalg.solve((a * (p * (1 - p))[:, None]).T @ a / len(y) + ridge * np.eye(len(w)), grad)
    return w


def auc(score, truth) -> float:
    rank = np.empty(len(score))
    rank[np.argsort(score, kind="stable")] = np.arange(len(score))
    p = truth.sum()
    return float((rank[truth].sum() - p * (p - 1) / 2) / (p * (~truth).sum()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nucls", type=Path, default=ROOT / "data/nucls")
    ap.add_argument("--model", type=Path, default=ROOT / "data/model/instanseg.pt")
    a = ap.parse_args()
    meta, x = read_nucls(a.nucls, NucleusFinder(a.model, threads=1))
    slide, test, label = meta[:, 1], meta[:, 2] == "test", meta[:, 3]
    y = label == "tumor_any"
    mean, sd = x[~test].mean(0), x[~test].std(0)
    z = (x - mean) / sd
    w = logistic(z[~test], y[~test].astype(float))
    p = 1 / (1 + np.exp(-(z @ w[:-1] + w[-1])))
    WEIGHTS.write_text(json.dumps({"names": NAMES, "mean": [round(float(v), 6) for v in mean], "sd": [round(float(v), 6) for v in sd],
                                   "coef": [round(float(v), 6) for v in w[:-1]], "intercept": round(float(w[-1]), 6)}, indent=1) + "\n")
    out = {
        "data": "NuCLS corrected single-rater set, official fold 1",
        "train": {"slides": len(set(slide[~test])), "nuclei": int((~test).sum())},
        "test": {"slides": len(set(slide[test])), "nuclei": int(test.sum())},
        "auc_test": round(auc(p[test], y[test]), 3),
        "auc_train": round(auc(p[~test], y[~test]), 3),
        "kept_test": {WORDS[k]: {"nuclei": int(n), "kept": round(float((p[test & (label == k)] > 0.5).mean()), 3)}
                      for k, n in Counter(label[test]).items()},
    }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/tumour_filter.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
