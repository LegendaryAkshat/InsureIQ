"""Local MLflow tracking. Only explicit, offline artifacts enter the store."""

import hashlib
import json
import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Any

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
from mlflow.tracking import MlflowClient

ROOT = Path("artifacts/mlflow")
EXPERIMENT = "InsureIQ"
FILES = (
    "model.joblib",
    "calibration.json",
    "feature_schema.json",
    "metrics.json",
    "explanations.json",
)


def client(root: Path = ROOT) -> MlflowClient:
    root.mkdir(parents=True, exist_ok=True)
    uri = "sqlite:///" + (root.resolve() / "tracking.db").as_posix()
    return MlflowClient(tracking_uri=uri, registry_uri=uri)


@contextmanager
def run(
    name: str, params: dict[str, Any], metrics: dict[str, float], root: Path = ROOT
) -> Iterator[tuple[MlflowClient, str]]:
    store = client(root)
    exp = store.get_experiment_by_name(EXPERIMENT)
    eid = (
        exp.experiment_id
        if exp
        else store.create_experiment(
            EXPERIMENT, artifact_location=(root.resolve() / "runs").as_uri()
        )
    )
    rid = store.create_run(eid, run_name=name).info.run_id
    try:
        for key, value in params.items():
            store.log_param(rid, key, str(value))
        for key, score in metrics.items():
            store.log_metric(rid, key, float(score))
        yield store, rid
    except BaseException:
        store.set_terminated(rid, "FAILED")
        raise
    else:
        store.set_terminated(rid)


def lineage(dataset: str, training: str) -> dict[str, Any]:
    return {
        "dataset_sha256": dataset,
        "train_sha256": training,
        "seed": 42,
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        **{
            p: version(p)
            for p in (
                "mlflow",
                "numpy",
                "pandas",
                "scikit-learn",
                "xgboost",
                "lightgbm",
                "optuna",
                "joblib",
            )
        },
    }


def record_search(path: Path, duration: float, root: Path = ROOT) -> str:
    selection = json.loads(path.read_bytes())
    winner = selection["trials"][selection["winner"]]
    params = (
        lineage(selection["dataset_sha256"], selection["train_sha256"])
        | winner["params"]
    )
    with run(
        "Optuna search",
        params | {"algorithm": "XGBoost", "folds": 5, "winner": selection["winner"]},
        {"cv_mae": winner["mae"], "search_seconds": duration},
        root,
    ) as (store, rid):
        for step, trial in enumerate(selection["trials"]):
            store.log_metric(rid, "trial_mae", trial["mae"], step=step)
        store.log_artifact(rid, str(path))
    return rid


def record_benchmark(path: Path, models: dict[str, object], root: Path = ROOT) -> None:
    results = json.loads(path.read_bytes())
    common = lineage(results["dataset_sha256"], results["train_sha256"])
    for features, group in results["scores"].items():
        for name, scores in group.items():
            estimator: Any = models[name]
            params = common | {
                "algorithm": name,
                "features": features,
                "folds": results["folds"],
            }
            with run(
                name + " / " + features,
                params,
                {"cv_" + k: v for k, v in scores.items()},
                root,
            ) as (store, rid):
                store.log_dict(rid, estimator.get_params(), "parameters.json")
                store.log_artifact(rid, str(path))


def record_bundle(folder: Path, selection: Path, digest: str, root: Path = ROOT) -> str:
    raw = (folder / "metadata.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Untrusted metadata")
    meta = json.loads(raw)
    if hashlib.sha256(selection.read_bytes()).hexdigest() != meta["selection_sha256"]:
        raise ValueError("Unmatched selection")
    for name in FILES:
        if (
            hashlib.sha256((folder / name).read_bytes()).hexdigest()
            != meta["sha256"][name]
        ):
            raise ValueError("Artifact mismatch")
    params = json.loads((folder / "feature_schema.json").read_bytes())["params"]
    scores = json.loads((folder / "metrics.json").read_bytes())["primary"]["all"]
    calibration = json.loads((folder / "calibration.json").read_bytes())
    trial = json.loads(selection.read_bytes())["trials"][meta["trial"]]
    if trial["params"] != params:
        raise ValueError("Trial parameters differ")
    metrics = {"test_" + key: value for key, value in scores.items()}
    metrics.update(
        cv_mae=trial["mae"],
        radius_usd=calibration["radius_usd"]["primary"],
        nominal=calibration["nominal"],
    )
    if "fit_seconds" in meta:
        metrics["fit_seconds"] = meta["fit_seconds"]
    info = {
        key: meta[key]
        for key in (
            "version",
            "commit",
            "dataset_sha256",
            "train_sha256",
            "seed",
            "trial",
            "selection_sha256",
        )
    }
    info.update(
        params | meta["versions"],
        algorithm="XGBoost",
        metadata_sha256=digest,
        folds=len(trial["fold_mae"]),
        source="replay" if "fit_seconds" in meta else "historical",
    )
    with run("Frozen model " + meta["version"], info, metrics, root) as (store, rid):
        for name in (*FILES, "metadata.json"):
            store.log_artifact(rid, str(folder / name), "bundle")
        store.log_artifact(rid, str(selection))
        for i, mae in enumerate(trial["fold_mae"]):
            store.log_metric(rid, "fold_mae", mae, step=i)
    return rid


if __name__ == "__main__":
    from backend.app.config import Settings

    settings = Settings()
    print(
        record_bundle(
            settings.artifacts, Path("docs/selection.json"), settings.metadata_sha256
        )
    )
