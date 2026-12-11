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
