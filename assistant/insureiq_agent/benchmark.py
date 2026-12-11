"""Run the same independent expectations against scripted ADK or live Gemini."""

import argparse
import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from .runtime import Unverified, ask, resolve

CASES = json.loads(Path(__file__).with_name("cases.json").read_bytes())


class Replay(BaseLlm):
    model: str = "scripted"
    tool: str
    args: dict

    async def generate_content_async(self, llm_request, stream=False):
        part = types.Part.from_function_call(name=self.tool, args=self.args)
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


async def evaluate(live=False):
    rows = []
    started = datetime.now(UTC)
    next_call = 0.0
    loop = asyncio.get_running_loop()
    for case in CASES:
        question = case["question"]
        item = resolve(question)
        label = "local refusal" if case["tool"] == "refused" else "tool"
        if live and label == "tool":
            await asyncio.sleep(max(0, next_call - loop.time()))
            next_call = loop.time() + 13
        reason = None
        if (item is None) != (label == "local refusal"):
            reason = "catalog mismatch"
        else:
            try:
                model = None if live else Replay(tool=case["tool"], args=case["args"])
                result = await asyncio.wait_for(
                    ask(question, live=live, model=model), timeout=60
                )
                if result["tool"] != case["tool"] or any(
                    token not in result["answer"] for token in case["must"]
                ):
                    reason = "tool or evidence mismatch"
            except Unverified:
                reason = "unverified response"
            except Exception as exc:  # noqa: BLE001 - retain type only, never provider payloads
                reason = type(exc).__name__
                code = getattr(exc, "code", None)
                if isinstance(code, int):
                    reason += f" HTTP {code}"
        rows.append({"question": question, "category": label, "failure": reason})
        if live:
            print(len(rows), label, reason or "passed", file=sys.stderr, flush=True)
    report = {
        "mode": os.environ.get("INSUREIQ_GEMINI_MODEL", "gemini-3.5-flash")
        if live
        else "scripted ADK",
        "passed": sum(row["failure"] is None for row in rows),
        "total": len(rows),
        "cases": rows,
    }
    if live:
        report["started_utc"] = started.isoformat()
        report["finished_utc"] = datetime.now(UTC).isoformat()
        for label in ("tool", "local refusal"):
            group = [r for r in rows if r["category"] == label]
            report[label] = {
                "passed": sum(r["failure"] is None for r in group),
                "total": len(group),
            }
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gemini", action="store_true")
    live = parser.parse_args().gemini
    if live:
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).resolve().parents[1] / ".env", interpolate=False)
        if not os.getenv("GOOGLE_API_KEY"):
            parser.error("Missing GOOGLE_API_KEY")
    report = asyncio.run(evaluate(live))
    print(json.dumps(report, indent=2))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
