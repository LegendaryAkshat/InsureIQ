import hashlib
import json

import joblib
import pandas as pd
import pytest

from ml import report
from ml.evaluate import evaluate, holdout, save, selected
from ml.prepare import prepare
from ml.training_data import training_data
from tests.test_benchmark import sample


def test_frozen_replay(tmp_path, monkeypatch):
    raw = tmp_path / "input.csv"
    frame = sample()
    pd.concat([frame, frame.assign(charges=frame.charges + 1)]).to_csv(raw, index=False)
    folder = prepare(raw, tmp_path)
    data = training_data(tmp_path)
    selection = {
        "train_sha256": data.train_sha256,
        "dataset_sha256": data.dataset_sha256,
        "seed": 42,
        "winner": 0,
        "trials": [
            {
                "params": {"n_estimators": 5, "expanded": False},
                "mae": 1.0,
                "fold_mae": [1.0] * 5,
            }
        ],
    }
    path = tmp_path / "selection.json"
    save(path, selection)
    out = tmp_path / "v1"
    evaluate(tmp_path, path, out)
    assert json.loads((out / "metrics.json").read_bytes())["primary"]["all"]["n"] == 15
    meta = json.loads((out / "metadata.json").read_bytes())
    for name, digest in meta["sha256"].items():
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest
    assert joblib.load(out / "model.joblib").predict(
        frame.drop(columns="charges")
    ).shape == (50,)
    for change in [{"seed": 0}, {"winner": 1}]:
        with pytest.raises(ValueError):
            selected(data, selection | change)
    seen = set()
    holdout(folder, "test.csv", seen)
    with pytest.raises(ValueError, match="overlapping"):
        holdout(folder, "test.csv", seen)
    monkeypatch.setattr(report, "training_data", lambda: data)
    report.publish(out, tmp_path)
    assert (tmp_path / "explanations.png").read_bytes().startswith(b"\x89PNG")
    (out / "model.joblib").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="mismatch"):
        report.verify(out)
