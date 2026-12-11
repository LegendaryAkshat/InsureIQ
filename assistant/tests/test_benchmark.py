import asyncio
import json
from pathlib import Path

from insureiq_agent.benchmark import CASES, evaluate
from insureiq_agent.runtime import CATALOG, resolve


def test_grounding_benchmark():
    assert len({c["question"] for c in CASES}) == len(CASES) >= 30
    assert {c["question"] for c in CASES if resolve(c["question"])} == {
        i.question for i in CATALOG.values()
    }
    report = asyncio.run(evaluate())
    assert report == json.loads(
        (Path(__file__).resolve().parents[1] / "offline-results.json").read_bytes()
    )
    assert report["passed"] == report["total"], [
        c for c in report["cases"] if c["failure"]
    ]
