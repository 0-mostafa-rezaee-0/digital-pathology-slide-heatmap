"""Guess which nuclei are tumour cells, from shape alone.

A clinical Ki-67 index counts invasive tumour cells only. The slides used here
have no tumour outline. Colour cannot help, because the brown stain is the very
thing being measured. What is left is geometry: breast cancer nuclei tend to be
large and rounded and to sit among similar ones, lymphocytes are small and
round, and fibroblasts are long and thin.

The weights come from scripts/fit_tumour.py, which learns them on NuCLS: breast
cancer tissue with another stain, where people named the nuclei. It is a rough
filter and it cannot tell cancer from normal gland cells.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

NAMES = ["log area", "eccentricity", "log area squared", "neighbours: log area", "neighbours: eccentricity",
         "neighbours: spread of log area", "log distance to neighbours"]
NEIGHBOURS = 6
WEIGHTS = Path(__file__).with_name("tumour_weights.json")


def features(x, y, area, ecc) -> np.ndarray:
    """One row per nucleus, using itself and its six nearest neighbours."""
    n = len(x)
    la = np.log(np.maximum(np.asarray(area, float), 1.0))
    ecc = np.asarray(ecc, float)
    k = min(NEIGHBOURS, n - 1)
    if k < 1:
        nb_la, nb_e, nb_s, d = la, ecc, np.zeros(n), np.full(n, 50.0)
    else:
        dist, idx = cKDTree(np.c_[x, y]).query(np.c_[x, y], k=k + 1)
        near = idx[:, 1:]
        nb_la, nb_e, nb_s = la[near].mean(1), ecc[near].mean(1), la[near].std(1)
        d = np.clip(dist[:, 1:].mean(1), 1.0, 100.0)
    return np.c_[la, ecc, la**2, nb_la, nb_e, nb_s, np.log(d)]


def probability(x, y, area, ecc, weights: dict | None = None) -> np.ndarray:
    w = weights or json.loads(WEIGHTS.read_text())
    if len(x) == 0:
        return np.empty(0)
    f = (features(x, y, area, ecc) - np.array(w["mean"])) / np.array(w["sd"])
    return 1 / (1 + np.exp(-(f @ np.array(w["coef"]) + w["intercept"])))
