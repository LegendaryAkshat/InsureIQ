import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.app.main import create_app
from tests.test_db import migrate


@pytest.fixture
def settings(bundle, tmp_path):
    url = f"sqlite:///{tmp_path / 'api.db'}"
    migrate(url)
    return bundle.model_copy(update={"database_url": SecretStr(url), "batch_limit": 2})


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


def test_routes(client, profile):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["version"] == "fixture"
    assert len(client.get("/openapi.json").json()["paths"]) == 11
    base = "/api/v1/"
    p = client.post(base + "predict", json=profile).json()
    assert (
        p["prediction_interval"]["lower"]
        <= p["estimated_charges"]
        <= p["prediction_interval"]["upper"]
    )
    other = profile | {"age": 60}
    batch = client.post(
        base + "predict/batch", json={"profiles": [profile, other]}
    ).json()
    comparison = client.post(
        base + "compare", json={"profile_a": profile, "profile_b": other}
    ).json()
    assert (
        batch[0]["estimated_charges"]
        == p["estimated_charges"]
        == comparison["a"]["estimated_charges"]
    )
    assert batch[1]["estimated_charges"] == comparison["b"]["estimated_charges"]
    assert comparison["difference_usd"] == round(
        batch[1]["estimated_charges"] - p["estimated_charges"], 2
    )
    explanation = client.post(base + "explain", json=profile).json()
    assert explanation["baseline"] + sum(
        explanation["contributions"].values()
    ) == pytest.approx(p["estimated_charges"], abs=0.11)
    assert client.get(base + "models").json()[0]["version"] == "fixture"
    assert client.get(base + "metrics").json()["scores"]["primary"]["all"]["n"] == 15
    assert "InsureIQ" in client.get(base + "model-card").json()["markdown"]
    assert client.get(base + "drift").json()["window"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"age": 17},
        {"age": 65},
        {"age": True},
        {"age": "35"},
        {"bmi": 15},
        {"bmi": 54},
        {"bmi": None},
        {"sex": "x"},
        {"smoker": False},
        {"region": "unknown"},
        {"children": 6},
        {"children": -1},
        {"extra": "private"},
    ],
)
def test_validation(client, profile, change):
    response = client.post("/api/v1/predict", json=profile | change)
    assert response.status_code == 422
    assert response.headers["x-request-id"] == response.json()["request_id"]
    assert "private" not in response.text


def test_batch_limits(client, profile):
    for rows in ([], [profile] * 3, [profile, {}]):
        assert (
            client.post("/api/v1/predict/batch", json={"profiles": rows}).status_code
            == 422
        )


def test_unavailable(settings, tmp_path):
    with TestClient(
        create_app(settings.model_copy(update={"artifacts": tmp_path}))
    ) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
        assert client.get("/api/v1/models").status_code == 503
