import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db import Metric
from backend.app.main import create_app


def test_metrics_auth(client):
    assert client.get("/metrics").status_code == 401
    assert (
        client.get("/metrics", headers={"Authorization": "Bearer wrong"}).status_code
        == 401
    )
    result = client.get("/metrics", headers={"Authorization": "Bearer test-secret"})
    assert "insureiq_requests_total" in result.text
    assert "test-secret" not in result.text


def test_no_token(settings):
    with TestClient(
        create_app(settings.model_copy(update={"metrics_token": None}))
    ) as c:
        assert (
            c.get("/metrics", headers={"Authorization": "Bearer "}).status_code == 401
        )


def test_cors(client):
    for origin, allowed in [
        ("http://localhost:3000", True),
        ("https://untrusted.example", False),
    ]:
        r = client.options(
            "/api/v1/predict",
            headers={"origin": origin, "access-control-request-method": "POST"},
        )
        assert (r.headers.get("access-control-allow-origin") == origin) == allowed


def test_rate_limit(settings, monkeypatch):
    monkeypatch.setattr("backend.app.main.monotonic", lambda: 1.0)
    with TestClient(
        create_app(settings.model_copy(update={"requests_per_minute": 1}))
    ) as c:
        assert c.get("/api/v1/models").status_code == 200
        result = c.get("/api/v1/models", headers={"X-Forwarded-For": "spoof"})
        assert result.status_code == 429 and "retry-after" in result.headers
        assert c.get("/health").status_code == 200
        monkeypatch.setattr("backend.app.main.monotonic", lambda: 61.0)
        assert c.get("/api/v1/models").status_code == 200


def test_body_limit(client):
    assert client.post("/api/v1/predict", content=b"x" * 131073).status_code == 413
    assert client.post("/api/v1/predict", content=iter([b"{}"])).status_code == 411


@pytest.mark.parametrize("body", ['{"bmi": NaN}', '{"bmi": Infinity}', "private-value"])
def test_no_echo(client, body):
    result = client.post(
        "/api/v1/predict", content=body, headers={"content-type": "application/json"}
    )
    assert result.status_code == 422
    assert body not in result.text


def test_privacy(client, caplog, profile, monkeypatch):
    caplog.set_level(logging.INFO, logger="uvicorn.error.insureiq")

    def broken(*args):
        raise ValueError("private-value")

    monkeypatch.setattr(client.app.state.predictor, "predict", broken)
    response = client.post("/api/v1/predict", json=profile)
    assert response.status_code == 500
    assert "private-value" not in response.text + caplog.text
    assert "southwest" not in caplog.text
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-request-id"] in caplog.text
    with Session(client.app.state.store.engine) as session:
        row = session.scalars(select(Metric)).one()
        assert set(row.__table__.columns.keys()) == {
            "day",
            "route",
            "status",
            "requests",
            "total_ms",
        }
        assert row.route == "/api/v1/predict" and row.status == 500
