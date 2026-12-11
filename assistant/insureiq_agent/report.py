"""Validate a saved live run and summarize it without querying Gemini."""

import json
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def render(report: dict) -> str:
    cases = json.loads((BASE / "insureiq_agent/cases.json").read_bytes())
    if report["mode"] != "gemini-3.5-flash":
        raise ValueError("Unexpected model for this evaluation")
    started, finished = (
        datetime.fromisoformat(report[k]) for k in ("started_utc", "finished_utc")
    )
    if not started.tzinfo or not finished.tzinfo or finished < started:
        raise ValueError("Invalid run timestamps")
    groups = {}
    failures = []
    for number, (case, row) in enumerate(zip(cases, report["cases"], strict=True), 1):
        tool = case["tool"]
        category = "local refusal" if tool == "refused" else "tool"
        if row["question"] != case["question"] or row["category"] != category:
            raise ValueError(f"Case {number} differs from the approved catalog")
        passed = row["failure"] is None
        groups.setdefault(tool, []).append(passed)
        if not passed:
            failures.append(
                f"- Case {number} · {case['question'] or '(blank)'} · {row['failure']}"
            )
    refusals = groups.pop("refused")
    calls = [ok for items in groups.values() for ok in items]
    for items, counts in [
        (calls, report["tool"]),
        (refusals, report["local refusal"]),
        (calls + refusals, report),
    ]:
        if (sum(items), len(items)) != (counts["passed"], counts["total"]):
            raise ValueError("Summary does not match case outcomes")
    lines = [
        "# Gemini live evaluation",
        "",
        f"Model `{report['mode']}` ran through Google ADK on {started.date()} UTC. One pass over the [fixed cases](insureiq_agent/cases.json) took {(finished - started).total_seconds():.0f} seconds including pacing. See the [case results](live-results.json).",
        "",
        f"**{sum(calls)}/{len(calls)} live requests passed ({sum(calls) / len(calls):.1%}).** A pass requires exactly one matching tool call, the expected ordered arguments and a verified answer containing the required evidence. The application supplies the final wording and values.",
        "",
        f"**{sum(refusals)}/{len(refusals)} local refusals passed.** These inputs never reached Gemini. They test the application boundary and are excluded from the live rate.",
        "",
        "| Expected tool | Passed | Cases |",
        "|---|---:|---:|",
        *[
            f"| `{name}` | {sum(items)} | {len(items)} |"
            for name, items in groups.items()
        ],
        "",
        "## Failures",
        "",
        *(failures or ["No failures were recorded in this run."]),
        "",
        "## Interpretation",
        "",
        "This measures end-to-end reliability for a fixed menu of synthetic questions. Sixteen questions compare ordered pairs of four profiles. The score does not establish free-form reasoning ability or clinical accuracy. Provider and transport errors count as unsuccessful requests and do not by themselves indicate an incorrect tool choice.",
        "",
        "From assistant, run `uv run --locked python -m insureiq_agent.report` to regenerate this summary offline. See the [evaluation instructions](README.md#evaluation) before making a new paid run.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    data = json.loads((BASE / "live-results.json").read_bytes())
    (BASE / "live-results.md").write_text(render(data), encoding="utf8")
