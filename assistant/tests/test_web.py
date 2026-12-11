import json
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from insureiq_agent import web


def test_dashboard_evidence():
    assert (
        json.loads((web.ROOT / "frontend/lib/answers.json").read_bytes())
        == web.snapshot()
    )


def test_loopback_budget(monkeypatch):
    client = TestClient(web.app, base_url="http://127.0.0.1:8118")
    stub = AsyncMock(return_value={"answer": "ok"})
    monkeypatch.setattr(web, "ask", stub)
    monkeypatch.setattr(web.app.state, "remaining", 1)
    assert client.post("/ask", json={"index": 1}).status_code == 403
    client.headers["Origin"] = web.ORIGIN
    for invalid in [
        {"index": -1},
        {"index": 29},
        {"index": True},
        {"index": 1, "prompt": "arbitrary"},
    ]:
        assert client.post("/ask", json=invalid).status_code == 422
    assert client.post("/ask", json={"index": 0}).status_code == 200
    assert client.post("/ask", json={"index": 1}).status_code == 429
    stub.assert_awaited_once_with(web.QUESTIONS[0].question, live=True)
