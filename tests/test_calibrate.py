import numpy as np
import pytest

from ml.calibrate import bounds, radius
from ml.fairness import assess
from tests.test_benchmark import sample


def test_rank_and_clipping():
    assert radius(np.arange(10.0), np.zeros(10)) == 9
    lo, hi = bounds(np.array([1.0, 10.0]), 3)
    assert lo.tolist() == [0, 7] and hi.tolist() == [4, 13]


@pytest.mark.parametrize(
    "x,y,a", [(5, 5, 0.1), (10, 9, 0.1), (10, 10, 0), (10, 10, 1), (0, 0, 0.5)]
)
def test_invalid_calibration(x, y, a):
    with pytest.raises(ValueError):
        radius(np.zeros(x), np.zeros(y), a)


def test_nonfinite():
    with pytest.raises(ValueError):
        radius(np.ones(10), np.full(10, np.nan))
    with pytest.raises(ValueError):
        bounds(np.ones(2), -1)


def test_subgroups():
    data = sample()
    results = assess(data, data.charges.to_numpy() + 2.0, 2.0)
    for key in ("age", "bmi", "region", "sex", "smoker"):
        assert sum(
            v["n"] for k, v in results.items() if k.startswith(key + " ")
        ) == len(data)
    assert results["all"]["coverage"] == 1.0
    assert results["sex male"]["bias"] == 2.0
    assert results["all"]["width"] == 4.0
