"""Split conformal intervals for nonnegative medical charges."""

import math

import numpy as np
from numpy.typing import NDArray

Vector = NDArray[np.float64]


def radius(actual: Vector, predicted: Vector, alpha: float = 0.1) -> float:
    if actual.ndim != 1 or actual.shape != predicted.shape or not 0 < alpha < 1:
        raise ValueError("Expected aligned vectors and a valid miscoverage rate")
    errors = np.abs(actual - predicted)
    rank = math.ceil((len(errors) + 1) * (1 - alpha))
    if rank > len(errors) or not np.isfinite(errors).all():
        raise ValueError("Insufficient finite calibration data")
    return float(np.sort(errors)[rank - 1])


def bounds(predicted: Vector, q: float) -> tuple[Vector, Vector]:
    if q < 0 or not math.isfinite(q) or not np.isfinite(predicted).all():
        raise ValueError("Invalid interval inputs")
    return np.maximum(0.0, predicted - q), np.maximum(0.0, predicted + q)
