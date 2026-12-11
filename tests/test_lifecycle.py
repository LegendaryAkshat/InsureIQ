"""Exercise a full MLflow lifecycle with isolated synthetic training records."""

import hashlib

import pandas as pd
import pytest

from ml.evaluate import evaluate, save
from ml.prepare import prepare
from ml.registry import NAME, register
from ml.replay import replay
from ml.tracking import client, record_bundle
from ml.training_data import training_data
from ml.tune import search
from tests.test_benchmark import sample


def test_replay_register_and_reject_tampering(tmp_path):
    frame = sample()
    raw = tmp_path / "synthetic.csv"
    pd.concat([frame.assign(charges=frame.charges + i) for i in range(5)]).to_csv(
        raw, index=False
    )
    prepare(raw, tmp_path)
    train = training_data(tmp_path)
    choice = search(train, 2)
    path = tmp_path / "selection.json"
    save(path, choice)
    root = tmp_path / "mlflow"
    run = replay(train, path, root)
    store = client(root)
    assert store.get_run(run).data.metrics["cv_mae"] == pytest.approx(
        choice["trials"][choice["winner"]]["mae"]
    )
    folder = tmp_path / "synthetic"
    evaluate(tmp_path, path, folder)
    pin = hashlib.sha256((folder / "metadata.json").read_bytes()).hexdigest()
    rid = record_bundle(folder, path, pin, root)
    with pytest.raises(ValueError, match="pinned"):
        register(rid, "f" * 64, root)
    version = register(rid, pin, root)
    assert register(rid, pin, root) == version
    registered = store.get_model_version_by_alias(NAME, "candidate")
    assert registered.run_id == rid
    saved = root / "runs" / rid / "artifacts" / "bundle"
    assert registered.source == saved.resolve().as_uri()
    (saved / "model.joblib").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="mismatch"):
        register(rid, pin, root)
    assert len(store.search_model_versions()) == 1
