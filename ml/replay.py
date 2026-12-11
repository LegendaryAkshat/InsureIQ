"""Verify the frozen training folds without reading either holdout."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np
from sklearn.model_selection import KFold, cross_val_score

from ml.evaluate import selected
from ml.tracking import ROOT, lineage, run
from ml.training_data import TrainingData, training_data
from ml.tune import build


def replay(train: TrainingData, selection: Path, root: Path = ROOT) -> str:
    choice = json.loads(selection.read_bytes())
    params = selected(train, choice)
    details = lineage(train.dataset_sha256, train.train_sha256) | params
    details.update(algorithm="XGBoost", folds=5, trial=choice["winner"])
    with run("Training-only replay", details, {}, root) as (store, rid):
        x = train.frame.drop(columns="charges")
        y = train.frame.charges
        model = build(params)
        start = perf_counter()
        errors = -cross_val_score(
            model,
            x,
            y,
            cv=KFold(5, shuffle=True, random_state=42),
            scoring="neg_mean_absolute_error",
            error_score="raise",
        )
        store.log_metric(rid, "cv_seconds", perf_counter() - start)
        store.log_metric(rid, "cv_mae", float(errors.mean()))
        for i, error in enumerate(errors):
            store.log_metric(rid, "fold_mae", float(error), step=i)
        np.testing.assert_allclose(
            errors, choice["trials"][choice["winner"]]["fold_mae"], rtol=0, atol=0.01
        )
        start = perf_counter()
        model.fit(x, y)
        store.log_metric(rid, "fit_seconds", perf_counter() - start)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.joblib"
            joblib.dump(model, path)
            store.log_artifact(rid, str(path))
        store.log_artifact(rid, str(selection))
    return rid


if __name__ == "__main__":
    print(replay(training_data(), Path("docs/selection.json")))
