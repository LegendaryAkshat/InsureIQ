"""Compare aggregate distributions. Neither labels nor model predictions are needed."""

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

NUMERIC: dict[str, list[float]] = {
    "age": [25, 30, 35, 40, 45, 50, 55, 60],
    "bmi": [18.5, 22, 25, 28, 30, 33, 36, 40],
    "children": [1, 2, 3, 4, 5],
}
CATEGORIES = {
    "sex": ["female", "male"],
    "smoker": ["no", "yes"],
    "region": ["northeast", "northwest", "southeast", "southwest"],
}


def divergence(reference: Sequence[int], current: Sequence[int]) -> tuple[float, float]:
    """PSI with half-count smoothing and unsmoothed base-two JS divergence."""
    a, b = np.asarray(reference, float), np.asarray(current, float)
    if (
        a.ndim != 1
        or a.shape != b.shape
        or any(
            not np.isfinite(v).all() or v.min(initial=0) < 0 or v.sum() <= 0
            for v in (a, b)
        )
    ):
        raise ValueError("Expected aligned nonempty histograms")
    p, q = a / a.sum(), b / b.sum()
    midpoint = (p + q) / 2
    js = 0.0
    for probs in (p, q):
        mask = probs > 0
        js += float(np.sum(probs[mask] * np.log2(probs[mask] / midpoint[mask]))) / 2
    epsilon = 0.5 / max(a.sum(), b.sum())
    p, q = (
        (p + epsilon) / (1 + len(p) * epsilon),
        (q + epsilon) / (1 + len(q) * epsilon),
    )
    return float(np.sum((p - q) * np.log(p / q))), js


def ks(reference: Sequence[float], current: Sequence[float]) -> float:
    a, b = np.sort(reference), np.sort(current)
    if not len(a) or not len(b) or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Expected finite samples")
    grid = np.union1d(a, b)
    return float(
        np.max(
            np.abs(
                np.searchsorted(a, grid, side="right") / len(a)
                - np.searchsorted(b, grid, side="right") / len(b)
            )
        )
    )


def histograms(frame: pd.DataFrame) -> dict[str, list[int]]:
    result = {}
    for key, cuts in NUMERIC.items():
        values = frame[key].to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError("Missing numeric data")
        result[key] = np.bincount(
            np.searchsorted(cuts, values, side="right"), minlength=len(cuts) + 1
        ).tolist()
    for key, levels in CATEGORIES.items():
        if not frame[key].isin(levels).all():
            raise ValueError("Invalid category")
        result[key] = [int((frame[key] == v).sum()) for v in levels]
    return result


def compare(reference: pd.DataFrame, current: pd.DataFrame) -> dict[str, float]:
    a, b = histograms(reference), histograms(current)
    result = {}
    for key, counts in a.items():
        psi, js = divergence(counts, b[key])
        if key in NUMERIC:
            result[key + "_psi"] = psi
            result[key + "_ks"] = ks(reference[key].tolist(), current[key].tolist())
        else:
            result[key + "_js"] = js
    return result


def experiment(reference: pd.DataFrame) -> dict[str, Any]:
    shifted = reference.copy()
    shifted["age"] = (shifted.age + 10).clip(upper=64)
    shifted.loc[shifted.index[::3], "smoker"] = "yes"
    return {
        "window": "Synthetic experiment · age +10 capped at 64, every third record set to smoker",
        "rows": len(reference),
        "control": compare(reference, reference),
        "statistics": compare(reference, shifted),
        "reference": histograms(reference),
        "shifted": histograms(shifted),
    }
