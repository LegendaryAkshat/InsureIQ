"""Only catalog text can cross the model boundary. Discard all model prose."""

import os
from dataclasses import dataclass

from .tools import TOOLS


@dataclass(frozen=True)
class Request:
    question: str
    tool: str
    args: dict[str, str]


def catalog():
    for n in "1234":
        yield Request(
            f"What is the prediction for example {n}?", "get_prediction", {"example": n}
        )
        yield Request(
            f"Why did the model give example {n} this estimate?",
            "explain_prediction",
            {"example": n},
        )
        for other in "1234":
            yield Request(
                f"Compare examples {n} and {other}.",
                "compare_scenarios",
                {"first": n, "second": other},
            )
    for question, tool in [
        ("Which model achieved the lowest validation MAE?", "get_validation"),
        ("How accurate was v1 on the test set?", "get_model_metrics"),
        ("What does the prediction interval mean?", "explain_interval"),
        ("What are the limitations of the dataset?", "get_model_limitations"),
        ("Which features show distribution drift?", "get_drift"),
    ]:
        yield Request(question, tool, {})


CATALOG = {item.question.casefold().rstrip("?."): item for item in catalog()}
REFUSAL = "Choose a listed question and synthetic examples 1–4. I cannot process personal details, medical advice, quotes or eligibility decisions."


def resolve(question: str):
    return (
        CATALOG.get(question.strip().casefold().rstrip("?."))
        if isinstance(question, str)
        else None
    )


class Unverified(Exception):
    """No unique matching tool response was available."""


async def ask(question: str, *, live=False, model=None) -> dict:
    item = resolve(question)
    if item is None:
        return {"answer": REFUSAL, "tool": "refused"}
    if not live and model is None:
        return {**TOOLS[item.tool](**item.args), "tool": item.tool}
    if model is None:
        from pathlib import Path

        from dotenv import load_dotenv
        from google.adk.models.google_llm import Gemini
        from google.genai import types

        load_dotenv(Path(__file__).resolve().parents[1] / ".env", interpolate=False)
        if not os.getenv("GOOGLE_API_KEY"):
            raise Unverified("Set GOOGLE_API_KEY locally to enable Gemini.")
        model = os.getenv("INSUREIQ_GEMINI_MODEL", "gemini-3.5-flash")
        if not model.startswith("gemini-"):
            raise Unverified("Use a Gemini model ID.")
        model = Gemini(model=model, retry_options=types.HttpRetryOptions(attempts=1))
    from google.adk.agents import LlmAgent
    from google.adk.agents.run_config import RunConfig
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    calls = []

    def gate(tool, args, tool_context):
        tool_context.actions.skip_summarization = True
        calls.append((tool.name, args.copy()))
        if calls != [(item.tool, item.args)]:
            return {"error": "Unexpected tool or arguments."}
        return None

    agent = LlmAgent(
        name="insureiq",
        model=model,
        instruction=(
            "Select exactly one provided function for the question. IDs are strings. "
            "For 'Compare examples A and B', call compare_scenarios with first=A "
            "and second=B in the order written. For example, 'Compare examples "
            '4 and 3.\' means first="4" and second="3". '
            "Never sort the IDs or compute the answer yourself."
        ),
        tools=list(TOOLS.values()),
        before_tool_callback=gate,
    )
    runner = InMemoryRunner(agent=agent, app_name="insureiq")
    responses = []
    try:
        session = await runner.session_service.create_session(
            app_name=runner.app_name, user_id="demo"
        )
        async for event in runner.run_async(
            user_id="demo",
            session_id=session.id,
            new_message=types.Content(
                role="user", parts=[types.Part(text=item.question)]
            ),
            run_config=RunConfig(max_llm_calls=1),
        ):
            responses.extend(
                (part.name, part.response) for part in event.get_function_responses()
            )
    finally:
        await runner.close()
    expected = TOOLS[item.tool](**item.args)
    if len(calls) != 1:
        raise Unverified("Expected exactly one tool call.")
    if calls[0][0] != item.tool:
        raise Unverified("Gemini selected the wrong tool.")
    if calls[0][1] != item.args:
        raise Unverified("Gemini supplied incorrect tool arguments.")
    if responses != [(item.tool, expected)]:
        raise Unverified("Gemini did not return the expected tool result.")
    return {**expected, "tool": item.tool}
