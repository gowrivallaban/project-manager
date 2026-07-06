"""Provider adapters: neutral messages/tools → each provider's wire format.

Pure conversion functions — no SDK client is constructed, so these run without
any API key. Also asserts get_provider fails fast on an unknown provider name.
"""

import pytest

from app.services.ai.providers.anthropic import _to_anthropic_messages, _to_anthropic_tools
from app.services.ai.providers.base import get_provider
from app.services.ai.providers.gemini import _to_gemini_contents, _to_gemini_tools
from app.services.ai.providers.openai import _to_openai_messages, _to_openai_tools

# A conversation that exercises text, a tool call, and a tool result.
NEUTRAL = [
    {"role": "user", "content": "list projects"},
    {
        "role": "assistant",
        "content": "Looking that up.",
        "tool_calls": [{"id": "t1", "name": "list_projects", "arguments": {}}],
    },
    {"role": "tool", "tool_call_id": "t1", "name": "list_projects", "content": '{"ok": true}'},
]

TOOLS = [
    {
        "name": "list_projects",
        "description": "List projects.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    }
]


def test_anthropic_message_conversion():
    msgs = _to_anthropic_messages(NEUTRAL)
    assert msgs[0]["role"] == "user"
    assistant = msgs[1]
    assert assistant["role"] == "assistant"
    assert any(b["type"] == "tool_use" and b["id"] == "t1" for b in assistant["content"])
    tool_turn = msgs[2]
    assert tool_turn["role"] == "user"
    assert tool_turn["content"][0]["type"] == "tool_result"
    assert tool_turn["content"][0]["tool_use_id"] == "t1"
    assert _to_anthropic_tools(TOOLS)[0]["input_schema"] == TOOLS[0]["parameters"]


def test_anthropic_merges_consecutive_tool_results():
    neutral = NEUTRAL + [
        {"role": "assistant", "content": "", "tool_calls": [{"id": "t2", "name": "x", "arguments": {}}]},
        {"role": "tool", "tool_call_id": "t2", "name": "x", "content": "a"},
    ]
    # Two separate assistant tool turns → two separate tool-result user turns.
    msgs = _to_anthropic_messages(neutral)
    result_turns = [m for m in msgs if m["role"] == "user" and m["content"][0].get("type") == "tool_result"]
    assert len(result_turns) == 2


def test_openai_message_conversion():
    msgs = _to_openai_messages("SYS", NEUTRAL)
    assert msgs[0] == {"role": "system", "content": "SYS"}
    assistant = next(m for m in msgs if m["role"] == "assistant")
    assert assistant["tool_calls"][0]["function"]["name"] == "list_projects"
    tool = next(m for m in msgs if m["role"] == "tool")
    assert tool["tool_call_id"] == "t1"
    assert _to_openai_tools(TOOLS)[0]["type"] == "function"


def test_gemini_message_conversion():
    contents = _to_gemini_contents(NEUTRAL)
    assert contents[0]["role"] == "user"
    model_turn = contents[1]
    assert model_turn["role"] == "model"
    assert any("function_call" in p for p in model_turn["parts"])
    tool_turn = contents[2]
    fr = tool_turn["parts"][0]["function_response"]
    assert fr["name"] == "list_projects"
    assert fr["response"] == {"ok": True}
    assert "function_declarations" in _to_gemini_tools(TOOLS)[0]


def test_unknown_provider_raises():
    class FakeAI:
        provider = "does-not-exist"
        active = type("A", (), {"model": "x"})()

        def api_key(self):
            return "k"

        max_tokens = 100

    class FakeConfig:
        ai = FakeAI()

    with pytest.raises(ValueError):
        get_provider(FakeConfig())
