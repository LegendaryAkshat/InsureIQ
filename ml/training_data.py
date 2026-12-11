"""Read only the verified training partition."""

import json
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from ml.data_validation import load


class TrainingData(NamedTuple):
    frame: pd.DataFrame
    dataset_sha256: str
    train_sha256: str


def training_data(root: Path = Path("data/splits")) -> TrainingData:
    manifests = list(root.glob("v1-*-42/manifest.json"))
    if len(manifests) != 1:
        raise ValueError("Expected exactly one seed-42 split under the split root")
    path = manifests[0]
    meta = json.loads(path.read_bytes())
    if (
        meta["schema_version"] != 1
        or meta["seed"] != 42
        or path.parent.name != f"v1-{meta['dataset_sha256']}-42"
    ):
        raise ValueError("Inconsistent split metadata")
    expected = meta["files"]["train.csv"]
    data = load(path.parent / "train.csv")
    if (
        data.duplicates
        or data.sha256 != expected["sha256"]
        or len(data.rows) != expected["rows"]
    ):
        raise ValueError("Training partition failed integrity check")
    return TrainingData(
        pd.DataFrame.from_records(data.rows, columns=data.rows[0]._fields),
        meta["dataset_sha256"],
        data.sha256,
    )
