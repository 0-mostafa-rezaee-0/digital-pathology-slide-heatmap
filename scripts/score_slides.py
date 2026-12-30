"""Find every nucleus on the slides and store the measurements.

    python scripts/score_slides.py --first 20 --jobs 4

Slides are taken in a fixed random order (seed 20261230), so the first 20 are a
random sample and not a hand-picked one. A stopped run picks up where it was.
Expect about ten minutes of one core for every five square millimetres of tissue.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from slidemap.nuclei import NucleusFinder  # noqa: E402
from slidemap.pipeline import save, score_slide  # noqa: E402
from slidemap.slide import Slide  # noqa: E402

SEED = 20261230


FINDER = None


def start(model: str) -> None:
    global FINDER
    FINDER = NucleusFinder(model, threads=1)


def one(job: tuple[str, str]) -> str:
    path, out = Path(job[0]), Path(job[1])
    target, skipped = out / f"{path.stem}.npz", out / f"{path.stem}.skipped.txt"
    if target.exists() or skipped.exists():
        return f"{path.stem}: done before"
    t, slide = time.time(), Slide(path)
    try:
        cells, info = score_slide(slide, FINDER, resume=out / f"{path.stem}.part.npz")
    except ValueError as e:  # for example a scan with no tissue on it
        skipped.write_text(f"{e}\n")
        return f"{path.stem}: skipped, {e}"
    finally:
        slide.close()
    save(target, cells, info)
    return f"{path.stem}: {len(cells)} nuclei, {info['tissue_mm2']} mm2, {time.time() - t:.0f} s"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slides", type=Path, default=ROOT / "data/slides")
    ap.add_argument("--out", type=Path, default=ROOT / "data/cells")
    ap.add_argument("--model", type=Path, default=ROOT / "data/model/instanseg.pt")
    ap.add_argument("--first", type=int, help="only this many slides of the random order")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    files = sorted(a.slides.glob("*.svs"))
    random.Random(SEED).shuffle(files)
    a.out.mkdir(parents=True, exist_ok=True)
    with get_context("spawn").Pool(a.jobs, start, (str(a.model),)) as pool:
        for line in pool.imap_unordered(one, [(str(f), str(a.out)) for f in files[: a.first]]):
            print(line, flush=True)


if __name__ == "__main__":
    main()
