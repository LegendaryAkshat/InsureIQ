"""Register verified educational candidates. No API pin or deployment is changed."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import url2pathname

from backend.app.config import Settings
from backend.app.predictor import Predictor
from backend.app.schemas import Profile
from ml.tracking import ROOT, client

NAME = "InsureIQ-XGBoost"


def gates(
    selection: dict[str, Any], metrics: dict[str, Any], cal: dict[str, Any]
) -> float:
    trials = selection["trials"]
    if len(trials) < 2 or not 0 <= selection["winner"] < len(trials):
        raise ValueError("Missing reference trials")
    for trial in trials:
        folds = trial["fold_mae"]
        if (
            len(folds) != 5
            or not all(math.isfinite(v) and v >= 0 for v in folds)
            or not math.isclose(sum(folds) / 5, trial["mae"])
        ):
            raise ValueError("Invalid cross-validation evidence")
    score = float(trials[selection["winner"]]["mae"])
    if score > min(t["mae"] for t in trials):
        raise ValueError("Candidate must match or improve the best validation baseline")
    if cal["nominal"] != 0.9 or cal["n"] < 9:
        raise ValueError("Invalid calibration")
    for key in ("primary", "without_sex"):
        radius = cal["radius_usd"][key]
        if not math.isfinite(radius) or radius <= 0:
            raise ValueError("Invalid calibration radius")
        cohort = metrics[key]
        for feature in ("age", "sex", "bmi", "region", "smoker"):
            groups = [v for k, v in cohort.items() if k.startswith(feature + " ")]
            if len(groups) < 2 or sum(row["n"] for row in groups) != cohort["all"]["n"]:
                raise ValueError("Incomplete subgroup analysis")
            for row in groups:
                if (
                    row["n"] <= 0
                    or not 0 <= row["coverage"] <= 1
                    or not all(
                        math.isfinite(row[m]) for m in ("mae", "rmse", "bias", "width")
                    )
                ):
                    raise ValueError("Invalid subgroup metrics")
    return score


def register(rid: str, pin: str, root: Path = ROOT) -> str:
    store = client(root)
    recorded = store.get_run(rid)
    if (
        recorded.info.status != "FINISHED"
        or recorded.data.params.get("metadata_sha256") != pin
    ):
        raise ValueError("Expected a completed, pinned bundle run")
    uri = urlsplit(recorded.info.artifact_uri)
    if uri.scheme != "file" or uri.netloc:
        raise ValueError("Expected local artifact storage")
    folder = (Path(url2pathname(uri.path)) / "bundle").resolve()
    if not folder.is_relative_to((root / "runs").resolve()):
        raise ValueError("Unexpected artifact location")
    service = Predictor(Settings(artifacts=folder, metadata_sha256=pin))
    meta = service.metadata
    raw = (folder.parent / "selection.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["selection_sha256"]:
        raise ValueError("Changed selection")
    selection = json.loads(raw)
    if (
        any(selection[k] != meta[k] for k in ("dataset_sha256", "train_sha256", "seed"))
        or selection["winner"] != meta["trial"]
    ):
        raise ValueError("Lineage mismatch")
    params = json.loads((folder / "feature_schema.json").read_bytes())["params"]
    if selection["trials"][meta["trial"]]["params"] != params:
        raise ValueError("Parameter mismatch")
    score = gates(
        selection,
        service.metrics,
        json.loads((folder / "calibration.json").read_bytes()),
    )
    example = json.loads((folder / "explanations.json").read_bytes())[
        "synthetic_example"
    ]
    live = service.explain(Profile(**example["profile"]))
    if abs(live.prediction.estimated_charges - example["prediction"]) > 0.01:
        raise ValueError("Inference mismatch")
    if not store.search_registered_models(filter_string=f"name = '{NAME}'"):
        store.create_registered_model(NAME)
    existing = store.search_model_versions(f"name = '{NAME}'")
    match = next(
        (v for v in existing if v.run_id == rid and v.source == folder.as_uri()), None
    )
    if match is None:
        match = store.create_model_version(
            NAME,
            folder.resolve().as_uri(),
            run_id=rid,
            tags={"metadata_sha256": pin, "cv_mae": str(score), "scope": "educational"},
        )
    store.set_registered_model_alias(NAME, "candidate", match.version)
    return str(match.version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id")
    print(register(parser.parse_args().run_id, Settings().metadata_sha256))
