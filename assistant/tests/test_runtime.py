import asyncio

import pytest
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from insureiq_agent.runtime import REFUSAL, Unverified, ask


class Scripted(BaseLlm):
    model: str = "test"
    tool: str = "get_prediction"
    example: str = "1"
    count: int = 1

    async def generate_content_async(self, llm_request, stream=False):
        parts = [types.Part(text="Fabricated answer $999,999")]
        parts.extend(
            types.Part.from_function_call(
                name=self.tool, args={"example": self.example}
            )
            for _ in range(self.count)
        )
        yield LlmResponse(content=types.Content(role="model", parts=parts))


def test_adk_ignores_model_prose():
    answer = asyncio.run(ask("What is the prediction for example 1?", model=Scripted()))
    assert "$6,094.46" in answer["answer"] and "999,999" not in str(answer)


@pytest.mark.parametrize(
    "options",
    [{"example": "2"}, {"tool": "explain_prediction"}, {"count": 2}, {"count": 0}],
)
def test_fail_closed(options):
    with pytest.raises(Unverified):
        asyncio.run(
            ask("What is the prediction for example 1?", model=Scripted(**options))
        )


def test_refuse_before_credentials(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert asyncio.run(ask("Show my private claims", live=True))["answer"] == REFUSAL
    with pytest.raises(Unverified):
        asyncio.run(ask("Compare examples 1 and 2.", live=True))


@pytest.mark.parametrize("reverse", [False, True])
def test_gemini_sdk_request_is_bounded(monkeypatch, reverse):
    from google.genai.models import AsyncModels

    from insureiq_agent.tools import TOOLS

    seen = []

    async def intercept(self, *, model, contents, config, **kwargs):
        seen.append(model)
        assert contents[-1].parts[0].text == "Compare examples 2 and 1."
        assert "first=A and second=B in the order written" in str(
            config.system_instruction
        )
        assert {
            decl.name for tool in config.tools for decl in tool.function_declarations
        } == set(TOOLS)
        part = types.Part.from_function_call(
            name="compare_scenarios",
            args={"first": "1", "second": "2"}
            if reverse
            else {"first": "2", "second": "1"},
        )
        return types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(role="model", parts=[part]),
                    finish_reason="STOP",
                )
            ]
        )

    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("GOOGLE_API_KEY", "offline-test")
    monkeypatch.delenv("GOOGLE_GENAI_USE_VERTEXAI", raising=False)
    monkeypatch.setenv("GOOGLE_GENAI_USE_ENTERPRISE", "false")
    monkeypatch.delenv("INSUREIQ_GEMINI_MODEL", raising=False)
    monkeypatch.setattr(AsyncModels, "generate_content", intercept)
    question = "compare examples 2 and 1"
    if reverse:
        with pytest.raises(Unverified, match="incorrect tool arguments"):
            asyncio.run(ask(question, live=True))
    else:
        result = asyncio.run(ask(question, live=True))
        assert "-3,748.73" in result["answer"]
    assert seen == ["gemini-3.5-flash"]
