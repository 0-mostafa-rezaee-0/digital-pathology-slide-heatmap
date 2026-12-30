"""slidemap slide.svs --model instanseg.pt --out folder"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .counter import is_counted, is_positive, is_scorable
from .fields import FIELD_RADIUS_UM, category, field_map, hottest, slide_index
from .pipeline import save, score_slide
from .slide import Slide

GROUPS = ["5% or less", "between 5% and 30%", "30% or more"]


def heatmap(slide: Slide, fm, step: float = 50.0, mpp: float = 8.0) -> Image.Image:
    """The slide with the field index painted over it and the hottest field circled."""
    base = Image.fromarray(slide.overview(mpp)).convert("RGBA")
    if not len(fm):
        return base.convert("RGB")
    cols, rows = int(fm.x.max() // step) + 1, int(fm.y.max() // step) + 1
    top = max(10.0, np.ceil(fm.index.max() / 10) * 10)
    paint = np.zeros((rows, cols, 4), np.uint8)
    paint[..., :3] = (181, 23, 138)
    ok = (fm.x >= 0) & (fm.y >= 0)
    paint[(fm.y[ok] // step).astype(int), (fm.x[ok] // step).astype(int), 3] = 20 + 190 * np.minimum(fm.index[ok] / top, 1)
    layer = Image.fromarray(paint, "RGBA").resize((round(cols * step / mpp), round(rows * step / mpp)), Image.Resampling.BILINEAR)
    base.alpha_composite(layer.crop((0, 0, *base.size)))
    i, r = hottest(fm), fm.radius
    ImageDraw.Draw(base).ellipse([(fm.x[i] - r) / mpp, (fm.y[i] - r) / mpp, (fm.x[i] + r) / mpp, (fm.y[i] + r) / mpp],
                                 outline=(25, 25, 25, 255), width=4)
    return base.convert("RGB")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Score a whole Ki-67 slide and draw its heatmap. Research use only.")
    ap.add_argument("slide", type=Path)
    ap.add_argument("--model", type=Path, default=Path("data/model/instanseg.pt"))
    ap.add_argument("--out", type=Path, default=Path("."))
    ap.add_argument("--mpp", type=float, help="micrometres per pixel, if the file does not say")
    ap.add_argument("--radius", type=float, default=FIELD_RADIUS_UM, help="field radius in micrometres")
    a = ap.parse_args(argv)
    from .nuclei import NucleusFinder

    slide = Slide(a.slide, a.mpp)
    cells, info = score_slide(slide, NucleusFinder(a.model), lambda i, n: print(f"\rtile {i} of {n}", end="", flush=True))
    print()
    keep, pos, ok = is_counted(cells), is_positive(cells), is_scorable(cells)
    fm = field_map(cells.x[keep], cells.y[keep], pos[keep], radius=a.radius, tissue=(cells.x[ok], cells.y[ok]))
    whole = slide_index(pos[keep])
    out = {"slide": a.slide.name, "tissue_mm2": info["tissue_mm2"], "nuclei": len(cells), "counted": int(keep.sum()),
           "index_percent": round(whole, 1) if keep.any() else None, "group": GROUPS[int(category(whole))] if keep.any() else None,
           "hottest_field_percent": round(float(fm.index.max()), 1) if len(fm) else None,
           "note": "Research demo. Not checked by a pathologist. Not for patient care."}
    if keep.sum() < 2000:
        out["warning"] = "Fewer than 2,000 tumour-like nuclei. The experiments in this project leave such slides out."
    a.out.mkdir(parents=True, exist_ok=True)
    save(a.out / f"{a.slide.stem}.npz", cells, info)
    (a.out / f"{a.slide.stem}.json").write_text(json.dumps(out, indent=1) + "\n")
    heatmap(slide, fm).save(a.out / f"{a.slide.stem}_heatmap.jpg", quality=85)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
