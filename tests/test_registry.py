import json
from pathlib import Path

import pytest

from ml.registry import gates


@pytest.fixture
def evidence():
    docs = Path("docs")
    evaluation = json.loads((docs / "evaluation.json").read_bytes())
    return (
        json.loads((docs / "selection.json").read_bytes()),
        evaluation["metrics"],
        evaluation["calibration"],
    )


def test_gates(evidence):
    assert gates(*evidence) == pytest.approx(2514.475, abs=0.01)
    evidence[1]["primary"]["all"]["r2"] = -2
    assert gates(*evidence) > 0


@pytest.mark.parametrize("failure", ["winner", "fold", "group", "radius", "coverage"])
def test_reject(evidence, failure):
    choice, metrics, cal = evidence
    if failure == "winner":
        choice["winner"] = 0
    if failure == "fold":
        choice["trials"][0]["fold_mae"] = []
    if failure == "group":
        del metrics["primary"]["sex female"]
    if failure == "radius":
        cal["radius_usd"]["primary"] = float("nan")
    if failure == "coverage":
        metrics["without_sex"]["sex male"]["coverage"] = 1.1
    with pytest.raises(ValueError):
        gates(*evidence)
