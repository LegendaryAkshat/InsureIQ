"""Append a labelled synthetic comparison to the model's drift history."""

import json
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from backend.app.config import Settings
from backend.app.db import Drift, Store
from backend.app.predictor import Predictor
from ml.drift import CATEGORIES, NUMERIC, experiment
from ml.training_data import training_data


def publish(store: Store, version: str, report: dict[str, Any]) -> None:
    store.check()
    with Session(store.engine) as session, session.begin():
        session.add(
            Drift(
                version=version,
                window=report["window"],
                statistics=report["statistics"],
            )
        )


def simulate(settings: Settings) -> dict[str, Any]:
    model = Predictor(settings)
    train = training_data()
    if train.train_sha256 != model.metadata["train_sha256"]:
        raise ValueError("Reference differs from the selected model")
    report = experiment(train.frame.drop(columns="charges"))
    report.update(
        version=model.model.version,
        train_sha256=train.train_sha256,
        cuts=NUMERIC,
        levels=CATEGORIES,
    )
    store = Store(settings.database_url.get_secret_value())
    try:
        publish(store, model.model.version, report)
    finally:
        store.engine.dispose()
    return report


if __name__ == "__main__":
    result = simulate(Settings())
    Path("docs/drift.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(result["statistics"])
