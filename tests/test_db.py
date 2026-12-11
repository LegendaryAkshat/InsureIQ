import os

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from backend.app.db import Drift, Experiment, Metric, ModelRow, Store
from backend.app.predictor import Predictor


def migrate(url):
    config = Config("alembic.ini")
    config.attributes["url"] = url
    command.upgrade(config, "head")
    return config


@pytest.mark.parametrize("dialect", ["sqlite", "postgresql"])
def test_migrations(tmp_path, bundle, dialect):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    if dialect == "postgresql":
        url = os.getenv("INSUREIQ_TEST_DATABASE_URL")
        if not url:
            pytest.skip("Set a disposable PostgreSQL test URL")
    db = Store(url)
    assert set(inspect(db.engine).get_table_names()) <= {"alembic_version"}, (
        "Tests require an empty database"
    )
    config = migrate(url)
    command.check(config)
    predictor = Predictor(bundle)
    db.register(predictor)
    db.register(predictor)
    for _ in range(2):
        db.record("/api/v1/predict", 200, 12.5)
    assert db.latest("fixture")["window"] is None
    with Session(db.engine) as session:
        assert session.get(ModelRow, "fixture").summary == predictor.metadata
        assert session.get(Experiment, "fixture").summary == predictor.metrics
        metric = session.scalars(select(Metric)).one()
        assert (metric.requests, metric.total_ms) == (2, 25)
        session.add(
            Drift(version="fixture", window="synthetic", statistics={"psi": 0.1})
        )
        session.commit()
    assert db.latest("fixture")["statistics"] == {"psi": 0.1}
    command.downgrade(config, "base")
    assert set(inspect(db.engine).get_table_names()) == {"alembic_version"}
    db.engine.dispose()
