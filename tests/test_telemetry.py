from prometheus_client import CollectorRegistry

from backend.app.predictor import Predictor
from backend.app.schemas import Profile
from backend.app.telemetry import Telemetry


def test_aggregate_release_and_privacy(client, profile):
    path = "/api/v1/telemetry"
    assert client.get(path).json()["p95_ms"] is None
    for _ in range(9):
        assert (
            client.post(
                "/api/v1/compare", json={"profile_a": profile, "profile_b": profile}
            ).status_code
            == 200
        )
    assert client.get(path).json()["summary"] is None
    client.post("/api/v1/predict/batch", json={"profiles": [profile, profile]})
    result = client.get(path).json()
    assert result["requests"] == 10
    assert sum(result["summary"]["charge_counts"]) == 20
    assert result["summary"]["mean_width"] > 0
    assert result["drift"] == {}
    assert result["p50_ms"] <= result["p95_ms"]
    client.post("/api/v1/explain", json=profile)
    assert client.get(path).json()["summary"] == result["summary"]
    client.post("/api/v1/predict", json={})
    metrics = client.get(
        "/metrics", headers={"authorization": "Bearer test-secret"}
    ).text
    assert "insureiq_missing_fields_total 6.0" in metrics
    assert "insureiq_interval_width_usd_count 21.0" in metrics
    assert "southwest" not in metrics


def test_quantile_and_reference(bundle, profile):
    monitor = Telemetry(CollectorRegistry())
    for ms in range(1, 101):
        monitor.timing(ms)
    item = Profile(**profile)
    monitor.observe([item] * 20, Predictor(bundle).predict([item] * 20))
    result = monitor.snapshot(monitor.features)
    assert 50 <= result["p50_ms"] <= 55
    assert 95 <= result["p95_ms"] <= 105
    assert len(result["drift"]) == 6 and not any(result["drift"].values())
