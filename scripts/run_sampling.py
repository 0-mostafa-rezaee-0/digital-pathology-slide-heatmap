"""How much does the score of a slide depend on where you look?

    python scripts/run_sampling.py --jobs 4

Reads the nuclei found by score_slides.py and writes results/sampling.json.
Every number compares a choice of region with the same counter on the whole
slide, so it measures the choice and not the counter.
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

from slidemap.counter import POSITIVE_DAB, is_counted, is_positive, is_scorable  # noqa: E402
from slidemap.fields import category, field_map, hottest, slide_index  # noqa: E402
from slidemap.pipeline import OVERVIEW_MPP, load  # noqa: E402
from slidemap.sampling import (chance_hotspot, computer_hotspot, coverage, design_effect, other_category,  # noqa: E402
                               random_fields, reader_hotspot, smaller_biopsy, stratified_fields, winners_luck)
from slidemap.slide import Slide  # noqa: E402
from slidemap.stainqc import brown_area_um2, nuclear_share  # noqa: E402
from slidemap.tissue import tissue_mask  # noqa: E402

MIN_CELLS, MIN_FIELDS, MIN_NUCLEAR = 2000, 20, 0.35
REPEATS = 2000
r1 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 2)


def spread(v: np.ndarray, whole: float) -> dict:
    lo, mid, hi = np.percentile(v, [2.5, 50, 97.5])
    return {"mean": r1(v.mean()), "low": r1(lo), "median": r1(mid), "high": r1(hi), "sd": r1(v.std()),
            "typical_error": r1(np.median(np.abs(v - whole))), "within_5": r1(np.mean(np.abs(v - whole) <= 5)),
            "other_group": r1(other_category(v, whole))}


def one_slide(job: tuple[str, str, str, float, float]) -> dict:
    cells_path, slide_path, which, threshold, min_nuclear = job
    name = Path(cells_path).stem
    cells, info = load(cells_path)
    pos = is_positive(cells, threshold)
    keep = is_counted(cells) if which == "tumour" else is_scorable(cells)
    out = {"slide": name, "tissue_mm2": info["tissue_mm2"], "nuclei": len(cells), "counted": int(keep.sum()),
           "left_out_as_hazy": r1(1 - is_scorable(cells).mean())}
    if slide_path:
        s = Slide(slide_path)
        out["nuclear_share"] = r1(nuclear_share(cells, brown_area_um2(
            s, tissue_mask(s.overview(OVERVIEW_MPP), OVERVIEW_MPP), OVERVIEW_MPP, info["white"])))
        s.close()
    x, y, p = cells.x[keep], cells.y[keep], pos[keep]
    if not len(p):
        return {**out, "used": False, "reason": "no cells"}
    whole = slide_index(p)
    ok = is_scorable(cells)
    tissue = (cells.x[ok], cells.y[ok])
    fm = field_map(x, y, p, tissue=tissue)
    out |= {"index": r1(whole), "index_all_nuclei": r1(slide_index(pos[is_scorable(cells)])), "fields": len(fm)}
    why = ("too few cells" if len(p) < MIN_CELLS else "too few places for a field" if len(fm) < MIN_FIELDS
           else "brown mostly outside nuclei" if out.get("nuclear_share", 1) < min_nuclear and whole > 1 else None)
    if why:
        return {**out, "used": False, "reason": why}
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    hot = float(fm.index[hottest(fm)])
    out |= {"used": True, "group": int(category(whole)), "hottest": r1(hot), "hottest_cells": int(fm.n[hottest(fm)]), "typical_field_cells": int(np.median(fm.n)), "hottest_group": int(category(hot)),
            "one_field": spread(fm.index[rng.integers(len(fm), size=REPEATS)], whole),
            "reader_hotspot": spread(reader_hotspot(fm, REPEATS, rng), whole),
            "stratified_4": spread(stratified_fields(fm, REPEATS, rng), whole)}
    for k in (3, 4, 5, 10):
        v, crowded = random_fields(fm, k, REPEATS // 4, rng)
        out[f"random_{k}"] = spread(v, whole) | {"crowded": r1(crowded)}
    # The hottest field again, after small changes that no guideline settles.
    shifts = [(dx, dy) for dx in (0, 17, 33) for dy in (0, 17, 33)]
    tops = [field_map(x, y, p, offset=o, tissue=tissue).index.max() for o in shifts]
    out["hottest_shifted"] = [r1(min(tops)), r1(max(tops))]
    out["hottest_by_radius"] = {str(int(r)): r1(computer_hotspot(x, y, p, radius=r, tissue=tissue)) for r in (150, 250, 400)}
    luck = chance_hotspot(x, y, p, 40, rng, tissue=tissue)
    out["hottest_if_even"] = {"mean": r1(luck.mean()), "high": r1(np.percentile(luck, 97.5))}
    out["winners_luck"] = r1(winners_luck(x, y, p, 40, rng, tissue=tissue))
    big = field_map(x, y, p, tissue=tissue, min_cells=300)
    if len(big) >= MIN_FIELDS:
        out["hottest_300_cells"] = r1(big.index.max())
        out["hottest_300_cells_if_even"] = r1(chance_hotspot(x, y, p, 40, rng, tissue=tissue, min_cells=300).mean())
    for share in (0.5, 0.25):
        h, a = smaller_biopsy(x, y, p, fm, share, 200, rng)
        out[f"part_{share}"] = {"hottest": r1(np.nanmean(h)), "average_off_by": r1(np.nanmedian(np.abs(a - whole)))}
    if whole > 0:
        cov = {}
        for n in (100, 200, 500, 1000):
            for spots, label in ((0, "scattered"), (1, "one spot"), (5, "five spots")):
                c = coverage(x, y, p, n, spots, 1000, rng)
                cov[f"{label} {n}"] = {k: r1(v) for k, v in c.items()}
                if spots == 1 and c["sd"]:
                    cov[f"{label} {n}"]["design_effect"] = r1(design_effect(c["sd"], whole, n))
        for spots in (3, 5, 10):
            c = coverage(x, y, p, 100 * spots, spots, 1000, rng, method="fields")
            cov[f"{spots} fields of 100, fields as evidence"] = {k: r1(v) for k, v in c.items()}
            c = coverage(x, y, p, 100 * spots, spots, 1000, rng)
            cov[f"{spots} fields of 100, cells as evidence"] = {k: r1(v) for k, v in c.items()}
        out["coverage"] = cov
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=Path, default=ROOT / "data/cells")
    ap.add_argument("--slides", type=Path, default=ROOT / "data/slides")
    ap.add_argument("--out", type=Path, default=ROOT / "results/sampling.json")
    ap.add_argument("--count", choices=["tumour", "all"], default="tumour", help="tumour-like nuclei, or every nucleus")
    ap.add_argument("--threshold", type=float, default=POSITIVE_DAB)
    ap.add_argument("--min-nuclear", type=float, default=MIN_NUCLEAR, help="leave out slides with less of their brown inside nuclei")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    jobs = []
    for f in sorted(a.cells.glob("*.npz")):
        if f.name.endswith(".part.npz"):
            continue
        s = a.slides / f"{f.stem}.svs"
        jobs.append((str(f), str(s) if s.exists() else "", a.count, a.threshold, a.min_nuclear))
    if not jobs:
        raise SystemExit(f"no scored slides in {a.cells}: run score_slides.py first")
    with ProcessPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(one_slide, jobs))
    empty = sorted(p.name.split(".")[0] for p in a.cells.glob("*.skipped.txt"))
    a.out.parent.mkdir(exist_ok=True)
    a.out.write_text(json.dumps({"counted": a.count, "positive_dab": a.threshold, "repeats": {"one field, reader hotspot, one from each level": REPEATS, "3 to 10 fields": REPEATS // 4, "intervals": 1000, "part of the tissue": 200, "shuffles": 40}, "no_tissue": empty,
                                 "rules": {"min_cells": MIN_CELLS, "min_fields": MIN_FIELDS, "min_nuclear_share": a.min_nuclear},
                                 "slides": rows}, indent=1) + "\n")
    print(f"{sum(r['used'] for r in rows)} of {len(rows)} slides used, written to {a.out}")


if __name__ == "__main__":
    main()
