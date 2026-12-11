import pytest

from ml.explain import explain
from ml.tune import build
from tests.test_benchmark import sample


@pytest.mark.parametrize("expanded", [False, True])
def test_treeshap(expanded):
    frame = sample()
    x = frame.drop(columns="charges")
    model = build({"expanded": expanded, "n_estimators": 8}).fit(x, frame.charges)
    report = explain(model, x)
    example = report["synthetic_example"]
    assert sum(example["components"].values()) == pytest.approx(
        example["prediction"], abs=0.1
    )
    assert "baseline" not in report["mean_absolute_usd"]
    assert "region" in report["mean_absolute_usd"]
    assert len(report["mean_absolute_usd"]) == (14 if expanded else 6)
