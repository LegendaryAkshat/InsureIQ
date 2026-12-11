"""Opt-in loopback bridge for the local dashboard. No public endpoint."""

import asyncio
import json
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from .runtime import CATALOG, ask
from .tools import ROOT, TOOLS

ORIGIN = "http://127.0.0.1:3106"
QUESTIONS = list(CATALOG.values())
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ORIGIN],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)
app.state.remaining = 0


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    index: int = Field(ge=0, lt=len(QUESTIONS))


@app.post("/ask")
async def query(selection: Selection, request: Request):
    if (
        request.headers.get("origin") != ORIGIN
        or request.headers.get("host") != "127.0.0.1:8118"
    ):
        raise HTTPException(403)
    if app.state.remaining <= 0:
        raise HTTPException(429)
    app.state.remaining -= 1
    try:
        return await asyncio.wait_for(
            ask(QUESTIONS[selection.index].question, live=True), timeout=60
        )
    except Exception:  # noqa: BLE001 - never expose provider payloads
        raise HTTPException(503, detail="No verified result.") from None


def snapshot():
    return [
        {"question": q.question, "tool": q.tool, **TOOLS[q.tool](**q.args)}
        for q in QUESTIONS
    ]


if __name__ == "__main__":
    import argparse

    import uvicorn
    from dotenv import load_dotenv

    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export", action="store_true")
    mode.add_argument(
        "--serve", type=int, choices=range(1, 31), metavar="REQUEST_LIMIT"
    )
    args = parser.parse_args()
    if args.export:
        (ROOT / "frontend/lib/answers.json").write_text(
            json.dumps(snapshot(), indent=2) + "\n", encoding="utf8"
        )
    else:
        load_dotenv(ROOT / "assistant/.env", interpolate=False)
        if not os.getenv("GOOGLE_API_KEY"):
            parser.error("Missing GOOGLE_API_KEY")
        app.state.remaining = args.serve
        uvicorn.run(
            app, host="127.0.0.1", port=8118, access_log=False, proxy_headers=False
        )
