"""Does the 95% interval keep its promise for the fields a person really drops?

run_sampling.py tests groups of 100 neighbouring cells. The web page and a real
reader use whole 0.5 mm fields, so this repeats the test with those: drop k
separate fields, build both intervals, and see how often each one holds the
score of the whole slide.

It also writes the worked example of the lesson: slide bau-09a and the first
four fields drawn with seed 0.

    python scripts/check_intervals.py      # about a minute on 4 cores

Writes results/interval_check.json and results/worked_example.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from slidemap.counter import is_counted, is_positive, is_scorable  # noqa: E402
from slidemap.fields import between_fields_interval, field_map, hottest, pick_apart, slide_index, wilson  # noqa: E402
from slidemap.pipeline import load  # noqa: E402

KS, REPEATS = (2, 3, 4, 5, 8, 10), 1000


def prepare(path: str):
    cells, _ = load(path)
    keep, ok = is_counted(cells), is_scorable(cells)
    p = is_positive(cells)[keep]
    return p, field_map(cells.x[keep], cells.y[keep], p, tissue=(cells.x[ok], cells.y[ok]))


def one_slide(path: str) -> dict:
    name = Path(path).stem
    p, fm = prepare(path)
    truth, rng = slide_index(p), np.random.default_rng(zlib.crc32(name.encode()) + 1)
    out = {"slide": name, "index": round(truth, 2)}
    for k in KS:
        held, width = np.zeros(2), []
        for _ in range(REPEATS):
            j = pick_apart(fm, k, rng)
            a, b = wilson(fm.k[j].sum(), fm.n[j].sum()), between_fields_interval(fm.k[j], fm.n[j])
            held += [a[0] <= truth <= a[1], b[0] <= truth <= b[1]]
            width.append(b[1] - b[0])
        out[str(k)] = {"cells": round(held[0] / REPEATS, 3), "fields": round(held[1] / REPEATS, 3), "width": round(float(np.median(width)), 1)}
    return out


def example(path: str) -> dict:
    p, fm = prepare(path)
    h, j = hottest(fm), pick_apart(fm, 4, np.random.default_rng(0))
    k, n = fm.k[j], fm.n[j]
    r = lambda v: [round(float(x), 1) for x in v]
    return {"slide": Path(path).stem, "seed": 0, "whole": [int(p.sum()), len(p)], "hottest": [int(fm.k[h]), int(fm.n[h])],
            "fields": [[int(a), int(b)] for a, b in zip(k, n)], "pooled_percent": round(100 * k.sum() / n.sum(), 1),
            "trust_the_cells": r(wilson(k.sum(), n.sum())), "trust_the_fields": r(between_fields_interval(k, n))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=Path, default=ROOT / "data/cells")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    used = [r["slide"] for r in json.loads((ROOT / "results/sampling.json").read_text())["slides"] if r["used"]]
    with ProcessPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(one_slide, [str(a.cells / f"{s}.npz") for s in used]))
    mean = {str(k): {w: round(float(np.mean([r[str(k)][w] for r in rows])), 3) for w in ("cells", "fields")}
            | {"lowest_slide": min(r[str(k)]["fields"] for r in rows), "width": round(float(np.median([r[str(k)]["width"] for r in rows])), 1)} for k in KS}
    (ROOT / "results/interval_check.json").write_text(json.dumps({"repeats": REPEATS, "field_um": 500, "mean": mean, "slides": rows}, indent=1) + "\n")
    (ROOT / "results/worked_example.json").write_text(json.dumps(example(str(a.cells / "bau-09a.npz")), indent=1) + "\n")
    print(json.dumps(mean, indent=1))


if __name__ == "__main__":
    main()
