import json
from pathlib import Path

import pytest

from insureiq_agent.report import render

ROOT = Path(__file__).resolve().parents[1]


def trial():
    report = json.loads((ROOT / "offline-results.json").read_bytes())
    report.update(
        mode="gemini-3.5-flash",
        started_utc="2026-01-01T00:00:00+00:00",
        finished_utc="2026-01-01T00:02:00+00:00",
    )
    report["tool"] = {"total": 29, "passed": 28}
    report["local refusal"] = {"total": 15, "passed": 15}
    report["passed"] = 43
    report["cases"][0]["failure"] = "ServerError HTTP 503"
    return report


def test_report_keeps_service_failures_in_denominator():
    text = render(trial())
    assert "28/29 live requests" in text and "15/15 local refusals" in text
    assert "ServerError HTTP 503" in text


@pytest.mark.parametrize("mutation", ["missing", "reordered", "inflated", "mislabeled"])
def test_reject_inconsistent_results(mutation):
    report = trial()
    if mutation == "missing":
        report["cases"].pop()
    elif mutation == "reordered":
        report["cases"].reverse()
    elif mutation == "inflated":
        report["tool"]["passed"] += 1
    else:
        report["cases"][0]["category"] = "local refusal"
    with pytest.raises(ValueError):
        render(report)


def test_published_run_matches_validated_summary():
    report = json.loads((ROOT / "live-results.json").read_bytes())
    assert render(report) == (ROOT / "live-results.md").read_text(encoding="utf8")
