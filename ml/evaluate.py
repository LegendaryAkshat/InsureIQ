"""Replay a frozen selection, calibrate both models, then evaluate once."""

import hashlib
import json
import subprocess
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.calibrate import radius
from ml.data_validation import load
from ml.explain import explain
from ml.fairness import assess
from ml.training_data import TrainingData, training_data
from ml.tune import build


def selected(data: TrainingData, selection: dict[str, Any]) -> dict[str, Any]:
    if (selection["dataset_sha256"], selection["train_sha256"], selection["seed"]) != (
        data.dataset_sha256,
        data.train_sha256,
        42,
    ):
        raise ValueError("Selection does not match training data")
    trials = selection["trials"]
    for trial in trials:
        if len(trial["fold_mae"]) != 5 or not np.isclose(
            np.mean(trial["fold_mae"]), trial["mae"]
        ):
            raise ValueError("Invalid fold scores")
    winner = min(range(len(trials)), key=lambda i: trials[i]["mae"])
    if winner != selection["winner"]:
        raise ValueError("Selection is not the CV minimum")
    return dict(trials[winner]["params"])


def holdout(folder: Path, name: str, seen: set[tuple[Any, ...]]) -> pd.DataFrame:
    expected = json.loads((folder / "manifest.json").read_bytes())["files"][name]
    data = load(folder / name)
    if (
        data.duplicates
        or expected["sha256"] != data.sha256
        or expected["rows"] != len(data.rows)
        or seen.intersection(data.rows)
    ):
        raise ValueError(f"Invalid or overlapping partition: {name}")
    seen.update(data.rows)
    return pd.DataFrame.from_records(data.rows, columns=data.rows[0]._fields)


def save(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def evaluate(root: Path, selection_path: Path, output: Path) -> None:
    train = training_data(root)
    frozen = selection_path.read_bytes()
    choice = json.loads(frozen)
    params = selected(train, choice)
    folder = root / f"v1-{train.dataset_sha256}-42"
    seen = set(train.frame.itertuples(index=False, name=None))
    models = {}
    times = {}
    for key in ("primary", "without_sex"):
        start = perf_counter()
        models[key] = build(params, include_sex=key == "primary").fit(
            train.frame.drop(columns="charges"), train.frame.charges
        )
        times[key] = perf_counter() - start
    cal = holdout(folder, "calibration.csv", seen)
    radii = {
        key: radius(
            cal.charges.to_numpy(),
            model.predict(cal.drop(columns="charges")).astype(float),
        )
        for key, model in models.items()
    }
    test = holdout(folder, "test.csv", seen)
    x = test.drop(columns="charges")
    scores = {
        key: assess(test, model.predict(x).astype(float), radii[key])
        for key, model in models.items()
    }
    explanation = explain(models["primary"], x)
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(models["primary"], output / "model.joblib")
    save(
        output / "calibration.json",
        {"nominal": 0.9, "n": len(cal), "radius_usd": radii},
    )
    save(output / "metrics.json", scores)
    save(output / "explanations.json", explanation)
    save(output / "feature_schema.json", {"inputs": list(x.columns), "params": params})
    save(
        output / "metadata.json",
        {
            "version": output.name,
            "fit_seconds": times["primary"],
            "dataset_sha256": train.dataset_sha256,
            "train_sha256": train.train_sha256,
            "selection_sha256": hashlib.sha256(frozen).hexdigest(),
            "trial": choice["winner"],
            "seed": 42,
            "commit": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            "versions": {
                p: version(p)
                for p in (
                    "numpy",
                    "pandas",
                    "scikit-learn",
                    "xgboost",
                    "optuna",
                    "joblib",
                )
            },
            "sha256": {
                name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                for name in (
                    "model.joblib",
                    "calibration.json",
                    "metrics.json",
                    "explanations.json",
                    "feature_schema.json",
                )
            },
        },
    )


if __name__ == "__main__":
    from ml.tracking import record_bundle

    output = Path("artifacts/v1")
    selection_path = Path("docs/selection.json")
    evaluate(Path("data/splits"), selection_path, output)
    print(
        record_bundle(
            output,
            selection_path,
            hashlib.sha256((output / "metadata.json").read_bytes()).hexdigest(),
        )
    )
