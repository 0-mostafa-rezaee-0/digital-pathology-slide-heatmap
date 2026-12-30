"""Turn the per-slide results into the few numbers that the README, the lesson and the web page quote.

    python scripts/summarise.py

Reads results/sampling*.json, counter_check.json and tumour_filter.json.
Writes results/summary.json and web/data/results.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
read = lambda n: json.loads((RES / n).read_text())
KS = (1, 3, 4, 5, 10)
CELLS = (100, 200, 500, 1000)


def mid(values) -> dict:
    v = np.array([x for x in values if x is not None], float)
    q = np.percentile(v, [0, 25, 50, 75, 100])
    return {"n": len(v), "median": round(float(q[2]), 2), "middle_half": [round(float(q[1]), 2), round(float(q[3]), 2)],
            "range": [round(float(q[0]), 2), round(float(q[4]), 2)], "mean": round(float(v.mean()), 2)}


def summarise(d: dict, only: set[str] | None = None) -> dict:
    used = [r for r in d["slides"] if r["used"] and (only is None or r["slide"] in only)]
    # Slides near 0% cannot vary much, so the main comparisons also get a view without them.
    mixed = [r for r in used if r["index"] >= 5]
    field = lambda r, k: r["one_field"] if k == 1 else r[f"random_{k}"]
    # Slides where k separate fields fit. Elsewhere the fields overlap and the comparison is not fair.
    room = lambda k: [r for r in used if k == 1 or r[f"random_{k}"]["crowded"] <= 0.05]
    out = {
        "slides_scored": len(d["slides"]), "slides_used": len(used),
        "left_out": {r["slide"]: r["reason"] for r in d["slides"] if not r["used"]} | {s: "no tissue on the scan" for s in d["no_tissue"]},
        "nuclei_counted": sum(r["counted"] for r in used), "nuclei_found": sum(r["nuclei"] for r in used),
        "groups_by_whole_slide": np.bincount([r["group"] for r in used], minlength=3).tolist(),
        "index": mid(r["index"] for r in used),
        "slides_at_5_or_more": len(mixed),
        "hottest_minus_whole": mid(r["hottest"] - r["index"] for r in used),
        "hottest_over_whole": mid(r["hottest"] / r["index"] for r in mixed),
        "even_slide_hottest_minus_whole": mid(r["hottest_if_even"]["mean"] - r["index"] for r in used),
        "luck_inside_the_hottest": mid(r["winners_luck"] for r in used),
        "with_300_cells": {"slides": sum("hottest_300_cells" in r for r in used),
                           "hottest_minus_whole": mid(r["hottest_300_cells"] - r["index"] for r in used if "hottest_300_cells" in r),
                           "even_slide": mid(r["hottest_300_cells_if_even"] - r["index"] for r in used if "hottest_300_cells" in r)},
        "cells_in_hottest": mid(r["hottest_cells"] for r in used),
        "cells_in_typical_field": mid(r["typical_field_cells"] for r in used),
        "hottest_above_luck": sum(r["hottest"] > r["hottest_if_even"]["high"] for r in used),
        "hottest_changes_group": sum(r["hottest_group"] != r["group"] for r in used),
        "reader_hotspot_minus_whole": mid(r["reader_hotspot"]["mean"] - r["index"] for r in used),
        "hottest_small_minus_large_field": mid(r["hottest_by_radius"]["150"] - r["hottest_by_radius"]["400"] for r in used
                                               if None not in (r["hottest_by_radius"]["150"], r["hottest_by_radius"]["400"])),
        "part_of_the_tissue": {share: {"hottest_change": mid(r[f"part_{share}"]["hottest"] - r["hottest"] for r in used),
                                       "average_off_by": mid(r[f"part_{share}"]["average_off_by"] for r in used)} for share in ("0.5", "0.25")},
        "random_fields": {str(k): {"slides": len(room(k)),
                                   "typical_error": mid(field(r, k)["typical_error"] for r in room(k)),
                                   "offset": mid(field(r, k)["mean"] - r["index"] for r in room(k)),
                                   "within_5_points": mid(field(r, k)["within_5"] for r in room(k)),
                                   "within_5_points_mixed": mid(field(r, k)["within_5"] for r in room(k) if r["index"] >= 5),
                                   "range_width": mid(field(r, k)["high"] - field(r, k)["low"] for r in room(k)),
                                   "other_group": mid(field(r, k)["other_group"] for r in room(k))} for k in KS},
        "stratified_4": {"typical_error": mid(r["stratified_4"]["typical_error"] for r in used),
                         "within_5_points": mid(r["stratified_4"]["within_5"] for r in used),
                         "other_group": mid(r["stratified_4"]["other_group"] for r in used)},
    }
    cov = [r["coverage"] for r in used if "coverage" in r]
    out["coverage"] = {k: mid(c[k]["covered"] for c in cov) for k in cov[0]}
    out["coverage_at_5_or_more"] = {k: mid(r["coverage"][k]["covered"] for r in mixed) for k in cov[0]}
    out["one_spot_sd"] = {str(n): mid(c[f"one spot {n}"]["sd"] for c in cov) for n in CELLS}
    out["interval_width"] = {k: mid(c[k]["width"] for c in cov) for k in cov[0]}
    out["design_effect"] = {str(n): mid(c[f"one spot {n}"].get("design_effect") for c in cov) for n in CELLS}
    ranks = lambda v: np.argsort(np.argsort(v))
    a, b = ranks([r["index"] for r in used]), ranks([r["hottest"] for r in used])
    out["rank_agreement_whole_and_hottest"] = round(float(np.corrcoef(a, b)[0, 1]), 3) if len(used) > 2 else None
    return out


def main() -> None:
    main_run = read("sampling.json")
    out = {"main": summarise(main_run)}
    same = {r["slide"] for r in main_run["slides"] if r["used"]}
    for name, file, only in (("every_nucleus", "sampling_every_nucleus.json", same), ("stricter_brown", "sampling_strict.json", same),
                             ("more_slides", "sampling_more_slides.json", None)):
        if (RES / file).exists():
            out[name] = summarise(read(file), only)
    # The stain rule is waived for slides with almost no brown (see run_sampling.py). How much do they matter?
    out["main"]["nuclei_found_on_all_scored_slides"] = sum(r["nuclei"] for r in main_run["slides"])
    if (RES / "limits_check.json").exists():
        rows = [r for r in read("limits_check.json")["slides"] if r["slide"] in same]
        out["main"]["index_in_windows_of_used_slides"] = {
            k: round(100 * sum(r[k]["tumour_like_brown"] for r in rows) / sum(r[k]["tumour_like"] for r in rows), 1) for k in ("as_used", "raised_dark_limit")}
    out["without_near_empty"] = summarise(main_run, {r["slide"] for r in main_run["slides"] if r["used"] and r["index"] > 1})
    (RES / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    used = sorted((r for r in main_run["slides"] if r["used"]), key=lambda r: r["index"])
    m = out["main"]
    web = {
        "slides": [{"slide": r["slide"], "index": r["index"], "hottest": r["hottest"], "luck": r["hottest_if_even"]["mean"],
                    "low": r["one_field"]["low"], "high": r["one_field"]["high"], "cells": r["counted"], "tissue": r["tissue_mm2"]} for r in used],
        "error_by_fields": [{"slide": r["slide"], "values": [r["one_field"]["typical_error"] if k == 1 else r[f"random_{k}"]["typical_error"] if r[f"random_{k}"]["crowded"] <= 0.05 else None for k in KS]} for r in used],
        "ks": KS, "cells": CELLS,
        "summary": m,
        "variants": {k: {"slides": v["slides_used"], "index": v["index"]["median"], "hottest_minus_whole": v["hottest_minus_whole"]["median"],
                         "changes_group": v["hottest_changes_group"], "one_field_error": v["random_fields"]["1"]["typical_error"]["median"],
                         "one_spot_500": v["coverage"]["one spot 500"]["mean"]} for k, v in out.items()},
        "counter": read("counter_check.json")["tile_limits"] if (RES / "counter_check.json").exists() else None,
        "field_intervals": read("interval_check.json")["mean"] if (RES / "interval_check.json").exists() else None,
        "filter": read("tumour_filter.json") if (RES / "tumour_filter.json").exists() else None,
    }
    (ROOT / "web/data").mkdir(parents=True, exist_ok=True)
    (ROOT / "web/data/results.json").write_text(json.dumps(web, separators=(",", ":")) + "\n")
    print(json.dumps(m, indent=1))


if __name__ == "__main__":
    main()
