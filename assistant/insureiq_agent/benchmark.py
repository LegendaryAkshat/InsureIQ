"""Run the same independent expectations against scripted ADK or live Gemini."""

import argparse
import asyncio
import json
import os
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
    for case in CASES:
        question = case["question"]
        item = resolve(question)
        label = "local refusal" if case["tool"] == "refused" else "tool"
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
        rows.append({"question": question, "category": label, "failure": reason})
        if live and label == "tool":
            await asyncio.sleep(2)
    return {
        "mode": os.environ.get("INSUREIQ_GEMINI_MODEL", "gemini-3.5-flash")
        if live
        else "scripted ADK",
        "passed": sum(row["failure"] is None for row in rows),
        "total": len(rows),
        "cases": rows,
    }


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
