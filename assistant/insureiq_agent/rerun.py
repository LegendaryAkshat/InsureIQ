"""Rerun failed live cases only, with an explicit request ceiling."""

import argparse
import asyncio
import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
from google.genai.errors import APIError

from .benchmark import CASES
from .report import BASE, render
from .runtime import Unverified, ask

RETRYABLE = {408, 429, 500, 502, 503, 504}


def retry_delay(exc):
    """Honor numeric Gemini RetryInfo without logging the provider body."""
    body = exc.details
    if isinstance(body, dict):
        error = body.get("error", body)
        if isinstance(error, dict):
            details = error.get("details", [])
            if isinstance(details, list):
                for detail in details:
                    if (
                        isinstance(detail, dict)
                        and detail.get("@type")
                        == "type.googleapis.com/google.rpc.RetryInfo"
                    ):
                        value = detail.get("retryDelay")
                        if isinstance(value, str) and re.fullmatch(
                            r"[0-9]{1,8}(?:\.[0-9]{1,9})?s", value
                        ):
                            return float(value[:-1])
    return 0.0


def failed_cases(baseline):
    render(baseline)
    return [
        (i, CASES[i - 1], row["failure"])
        for i, row in enumerate(baseline["cases"], 1)
        if row["category"] == "tool" and row["failure"] is not None
    ]


async def evaluate(
    baseline, budget, *, model_id=None, invoke=ask, sleep=asyncio.sleep, progress=False
):
    pending = failed_cases(baseline)
    if not len(pending) <= budget <= len(pending) + 4:
        raise ValueError(
            "Budget must cover each failed case with at most four extra attempts"
        )
    started = datetime.now(UTC)
    rows = [
        {
            "case": i,
            "question": case["question"],
            "tool": case["tool"],
            "prior_failure": prior,
            "attempts": [],
        }
        for i, case, prior in pending
    ]
    retries = []
    cooldown = 0.0
    remaining = budget

    async def attempt(row, case):
        nonlocal cooldown, remaining
        await sleep(cooldown)
        remaining -= 1
        cooldown = 15.0
        status = None
        failure = None
        retryable = False
        try:
            result = await asyncio.wait_for(
                invoke(case["question"], live=True), timeout=60
            )
            if result["tool"] != case["tool"] or any(
                token not in result["answer"] for token in case["must"]
            ):
                failure = "tool or evidence mismatch"
        except Unverified:
            failure = "unverified response"
        except TimeoutError:
            retryable = True
            failure = "timeout"
        except APIError as exc:
            status = exc.code
            failure = f"HTTP {status}"
            retryable = status in RETRYABLE
            cooldown = max(45.0 if status == 429 else 15.0, retry_delay(exc))
        except Exception as exc:  # noqa: BLE001 - record the type, never credentials or provider text
            failure = type(exc).__name__
        row["attempts"].append(
            {"failure": failure, "http_status": status, "cooldown_seconds": cooldown}
        )
        row["failure"] = failure
        if progress:
            print(
                f"Case {row['case']} attempt {len(row['attempts'])} {failure or 'passed'}",
                file=sys.stderr,
                flush=True,
            )
        return retryable

    for row, (_, case, _) in zip(rows, pending, strict=True):
        if cooldown > 120:
            row["failure"] = "provider cooldown exceeds run limit"
            continue
        if await attempt(row, case):
            retries.append((row, case))
    for row, case in retries:
        if remaining <= 0 or cooldown > 120:
            break
        await attempt(row, case)
    return {
        "model": model_id or baseline["mode"],
        "started_utc": started.isoformat(),
        "finished_utc": datetime.now(UTC).isoformat(),
        "request_budget": budget,
        "attempts": budget - remaining,
        "passed": sum(row["failure"] is None for row in rows),
        "total": len(rows),
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-requests", type=int, required=True)
    parser.add_argument(
        "--model", choices=["gemini-3.5-flash", "gemini-3.5-flash-lite"]
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    baseline = json.loads((BASE / "live-results.json").read_bytes())
    load_dotenv(BASE / ".env", interpolate=False)
    if not os.getenv("GOOGLE_API_KEY"):
        parser.error("Missing GOOGLE_API_KEY")
    model_id = args.model or baseline["mode"]
    os.environ["INSUREIQ_GEMINI_MODEL"] = model_id
    if args.output.exists():
        parser.error("Choose a new report path")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = asyncio.run(
        evaluate(baseline, args.max_requests, model_id=model_id, progress=True)
    )
    with args.output.open("x", encoding="utf8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")
    print(
        f"{report['passed']}/{report['total']} cases verified across {report['attempts']} requests"
    )
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
