"""Aggregate evaluation only. Positive bias means overprediction."""

import numpy as np
import pandas as pd
from sklearn.metrics import r2_score

from ml.calibrate import Vector, bounds


def assess(
    frame: pd.DataFrame, predicted: Vector, q: float
) -> dict[str, dict[str, float]]:
    actual = frame.charges.to_numpy(dtype=float)
    if predicted.shape != actual.shape or not len(actual):
        raise ValueError("Expected one prediction per record")
    lo, hi = bounds(predicted, q)
    error = predicted - actual
    groups = {"all": np.ones(len(frame), dtype=bool)}
    categories = {
        "age": pd.cut(frame.age, [0, 30, 45, 60, 100], right=False),
        "bmi": pd.cut(frame.bmi, [0, 18.5, 25, 30, 100], right=False),
        "sex": frame.sex,
        "smoker": frame.smoker,
        "region": frame.region,
    }
    for name, values in categories.items():
        for value in sorted(values.unique()):
            groups[f"{name} {value}"] = (values == value).to_numpy()
    results = {}
    for label, mask in groups.items():
        e = error[mask]
        results[label] = {
            "n": len(e),
            "mae": float(np.mean(abs(e))),
            "rmse": float(np.sqrt(np.mean(e**2))),
            "bias": float(e.mean()),
            "p90_absolute_error": float(np.quantile(abs(e), 0.9)),
            "coverage": float(((lo <= actual) & (actual <= hi))[mask].mean()),
            "width": float((hi - lo)[mask].mean()),
        }
    results["all"]["r2"] = float(r2_score(actual, predicted))
    return results
