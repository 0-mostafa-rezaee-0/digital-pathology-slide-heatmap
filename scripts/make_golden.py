"""Write tests/golden.json: made-up cells and the answers Python gives, for the JavaScript twin to match."""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from build_web import pack  # noqa: E402
from slidemap.fields import between_fields_interval, category, field_map, hottest, slide_index, wilson  # noqa: E402


def build() -> dict:
    rng = np.random.default_rng(7)
    n = 6000
    x, y = np.round(rng.uniform(100, 2600, n) * 2) / 2, np.round(rng.uniform(100, 1900, n) * 2) / 2
    p = rng.random(n) < np.where(x < 900, 0.55, 0.08)
    t = rng.random(n) < 0.7
    s = y < 1500  # the lower part plays a place that cannot be scored
    t &= s
    fm = field_map(x[t], y[t], p[t], radius=250, tissue=(x[s], y[s]))
    i = hottest(fm)
    some = rng.choice(len(fm), 12, replace=False)
    row = lambda j: {"x": float(fm.x[j]), "y": float(fm.y[j]), "n": int(fm.n[j]), "k": int(fm.k[j])}
    sets = [some[:2], some[2:5], some[5:12]]

    def size(r: int) -> dict:
        m = field_map(x[t], y[t], p[t], radius=r, tissue=(x[s], y[s]))
        h = hottest(m)
        return {"radius": r, "fields": int(((m.x > 0) & (m.y > 0)).sum()), "n": int(m.n[h]), "k": int(m.k[h])}

    # Fields whose centre lies left of or above the slide exist in Python only; the page starts its grid at 0.
    inside = (fm.x > 0) & (fm.y > 0)
    return {
        "cells": base64.b64encode(pack(x, y, p, t, s)).decode(),
        "counted": int(t.sum()), "index": slide_index(p[t]),
        "fields": int(inside.sum()), "hottest": row(i), "sample": [row(j) for j in some],
        "sizes": [size(r) for r in (200, 400)],
        "intervals": [{"fields": [row(j) for j in s],
                       "cells": wilson(fm.k[s].sum(), fm.n[s].sum()),
                       "between": between_fields_interval(fm.k[s], fm.n[s])} for s in sets],
        "groups": [[v, int(category(v))] for v in (0, 5, 5.01, 29.99, 30, 100)],
    }


if __name__ == "__main__":
    (ROOT / "tests/golden.json").write_text(json.dumps(build(), indent=1) + "\n")
