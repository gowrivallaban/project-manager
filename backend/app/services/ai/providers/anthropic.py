"""Anthropic SDK adapter. Converts neutral messages ↔ Messages API blocks."""

from __future__ import annotations

from typing import Any, Iterator

from app.services.ai.providers.base import AIEvent, ToolCall


def _to_anthropic_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Neutral messages → Anthropic ``messages`` list.

    Consecutive tool results are merged into one ``user`` turn of tool_result
    blocks (the API expects them grouped after the assistant's tool_use turn).
    """
    out: list[dict[str, Any]] = []
    for msg in messages:
        role = msg["role"]
        if role == "user":
            out.append({"role": "user", "content": [{"type": "text", "text": msg.get("content", "")}]})
        elif role == "assistant":
            blocks: list[dict[str, Any]] = []
            if msg.get("content"):
                blocks.append({"type": "text", "text": msg["content"]})
            for tc in msg.get("tool_calls", []):
                blocks.append(
                    {"type": "tool_use", "id": tc["id"], "name": tc["name"], "input": tc.get("arguments", {})}
                )
            out.append({"role": "assistant", "content": blocks})
        elif role == "tool":
            block = {
                "type": "tool_result",
                "tool_use_id": msg["tool_call_id"],
                "content": msg.get("content", ""),
            }
            # Merge into the previous turn if it is already a tool-result group.
            if out and out[-1]["role"] == "user" and all(
                b.get("type") == "tool_result" for b in out[-1]["content"]
            ):
                out[-1]["content"].append(block)
            else:
                out.append({"role": "user", "content": [block]})
    return out


def _to_anthropic_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
        for t in tools
    ]


class AnthropicProvider:
    def __init__(self, model: str, api_key: str, max_tokens: int):
        from anthropic import Anthropic

        self._client = Anthropic(api_key=api_key)
        self._model = model
        self._max_tokens = max_tokens

    def stream_turn(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> Iterator[AIEvent]:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "system": system,
            "messages": _to_anthropic_messages(messages),
        }
        if tools:
            kwargs["tools"] = _to_anthropic_tools(tools)

        with self._client.messages.stream(**kwargs) as stream:
            for event in stream:
                if (
                    event.type == "content_block_delta"
                    and getattr(event.delta, "type", None) == "text_delta"
                ):
                    yield AIEvent(type="text", text=event.delta.text)
            final = stream.get_final_message()

        for block in final.content:
            if block.type == "tool_use":
                yield AIEvent(
                    type="tool_call",
                    tool_call=ToolCall(id=block.id, name=block.name, arguments=dict(block.input)),
                )
        yield AIEvent(type="end")
