import hashlib

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.app.config import Settings
from backend.app.main import create_app
from ml.evaluate import evaluate, save
from ml.prepare import prepare
from ml.training_data import training_data
from tests.test_benchmark import sample
from tests.test_db import migrate


@pytest.fixture(scope="session")
def bundle(tmp_path_factory):
    root = tmp_path_factory.mktemp("bundle")
    raw = root / "input.csv"
    frame = sample()
    pd.concat([frame, frame.assign(charges=frame.charges + 1)]).to_csv(raw, index=False)
    prepare(raw, root)
    data = training_data(root)
    save(
        root / "choice.json",
        {
            "train_sha256": data.train_sha256,
            "dataset_sha256": data.dataset_sha256,
            "seed": 42,
            "winner": 0,
            "trials": [
                {
                    "params": {"n_estimators": 5, "expanded": True},
                    "mae": 1.0,
                    "fold_mae": [1.0] * 5,
                }
            ],
        },
    )
    out = root / "fixture"
    evaluate(root, root / "choice.json", out)
    return Settings(
        artifacts=out,
        metadata_sha256=hashlib.sha256(
            (out / "metadata.json").read_bytes()
        ).hexdigest(),
        database_url="sqlite://",
        metrics_token="test-secret",
    )


@pytest.fixture
def profile():
    return {
        "age": 35,
        "sex": "male",
        "bmi": 27.5,
        "children": 1,
        "smoker": "no",
        "region": "southwest",
    }


@pytest.fixture
def settings(bundle, tmp_path):
    url = f"sqlite:///{tmp_path / 'api.db'}"
    migrate(url)
    return bundle.model_copy(update={"database_url": SecretStr(url), "batch_limit": 2})


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c
