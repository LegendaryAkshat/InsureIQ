import json

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor

from ml import benchmark
from ml.preprocessing import EXTRA
from ml.training_data import TrainingData


def sample():
    values = np.arange(50)
    return pd.DataFrame(
        {
            "age": 18 + values % 40,
            "bmi": 21 + values % 12,
            "children": values % 4,
            "sex": ["male", "female"] * 25,
            "region": ["northwest", "southwest"] * 25,
            "smoker": ["yes", "no"] * 25,
            "charges": 500 + values * 10,
        }
    )


def test_five_fold_scores_repeat():
    model = DummyRegressor(strategy="constant", constant=500)
    first = benchmark.evaluate(sample(), model, ())
    second = benchmark.evaluate(sample(), model, ())
    assert first["mae"] == 245
    for key in ["mae", "sd", "rmse", "r2"]:
        assert first[key] == second[key]
    assert first["p95_ms"] >= first["p50_ms"] > 0
    assert not hasattr(model, "constant_")


def test_report_and_ablations(tmp_path, monkeypatch):
    assert len(benchmark.candidates()) == 7
    monkeypatch.setattr(benchmark, "candidates", lambda: {"Dummy": DummyRegressor()})
    benchmark.benchmark(TrainingData(sample(), "raw", "train"), tmp_path)
    result = json.loads((tmp_path / "benchmark.json").read_text())
    assert result["folds"] == 5 and result["train_sha256"] == "train"
    assert set(result["omissions"]) == set(EXTRA)
    assert (
        result["scores"]["Original"]["Dummy"]["mae"]
        == result["scores"]["Expanded"]["Dummy"]["mae"]
    )
    assert "Feature ablation with Dummy" in (
        tmp_path / "benchmark_report.md"
    ).read_text(encoding="utf-8")
