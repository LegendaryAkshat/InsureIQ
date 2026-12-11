import asyncio
import json

from google.genai.errors import ClientError, ServerError

from insureiq_agent.report import BASE
from insureiq_agent.rerun import evaluate, failed_cases, retry_delay


def test_fair_first_pass_and_bounded_retry():
    baseline = json.loads((BASE / "live-results.json").read_bytes())
    cases = failed_cases(baseline)
    assert len(cases) == 16
    calls = []
    delays = []

    async def fake(question, *, live):
        assert live
        calls.append(question)
        if len(calls) <= 16:
            raise ServerError(503, {"error": {}})
        case = next(c for _, c, _ in cases if c["question"] == question)
        return {"tool": case["tool"], "answer": " ".join(case["must"])}

    async def sleep(seconds):
        delays.append(seconds)

    result = asyncio.run(evaluate(baseline, 20, invoke=fake, sleep=sleep))
    assert calls[:16] == [case["question"] for _, case, _ in cases]
    assert calls[16:] == calls[:4]
    assert result["passed"] == 4 and result["attempts"] == 20
    assert delays == [0] + [15] * 19


def test_provider_delay():
    error = ClientError(
        429,
        {
            "error": {
                "details": [
                    {
                        "@type": "type.googleapis.com/google.rpc.RetryInfo",
                        "retryDelay": "47.5s",
                    }
                ]
            }
        },
    )
    assert retry_delay(error) == 47.5


def test_honors_long_provider_cooldown():
    baseline = json.loads((BASE / "live-results.json").read_bytes())
    called = []

    async def fake(question, *, live):
        called.append(question)
        raise ClientError(
            429,
            {
                "error": {
                    "details": [
                        {
                            "@type": "type.googleapis.com/google.rpc.RetryInfo",
                            "retryDelay": "121s",
                        }
                    ]
                }
            },
        )

    async def sleep(seconds):
        assert seconds == 0

    result = asyncio.run(evaluate(baseline, 20, invoke=fake, sleep=sleep))
    assert len(called) == result["attempts"] == 1
    assert result["cases"][0]["attempts"][0]["cooldown_seconds"] == 121
    assert all(not row["attempts"] for row in result["cases"][1:])


def test_does_not_retry_unverified_answers():
    baseline = json.loads((BASE / "live-results.json").read_bytes())

    async def fake(question, *, live):
        return {"tool": "invented", "answer": "invented"}

    async def sleep(seconds):
        pass

    result = asyncio.run(evaluate(baseline, 20, invoke=fake, sleep=sleep))
    assert result["attempts"] == 16
    assert result["passed"] == 0
    assert all(row["failure"] == "tool or evidence mismatch" for row in result["cases"])
