"""OpenAI SDK adapter. Neutral messages map almost 1:1 to chat completions."""

from __future__ import annotations

import json
from typing import Any, Iterator

from app.services.ai.providers.base import AIEvent, ToolCall


def _to_openai_messages(system: str, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [{"role": "system", "content": system}]
    for msg in messages:
        role = msg["role"]
        if role == "user":
            out.append({"role": "user", "content": msg.get("content", "")})
        elif role == "assistant":
            entry: dict[str, Any] = {"role": "assistant", "content": msg.get("content", "") or None}
            if msg.get("tool_calls"):
                entry["tool_calls"] = [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc.get("arguments", {})),
                        },
                    }
                    for tc in msg["tool_calls"]
                ]
            out.append(entry)
        elif role == "tool":
            out.append(
                {"role": "tool", "tool_call_id": msg["tool_call_id"], "content": msg.get("content", "")}
            )
    return out


def _to_openai_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["parameters"],
            },
        }
        for t in tools
    ]


class OpenAIProvider:
    def __init__(self, model: str, api_key: str, max_tokens: int):
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key)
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
            "max_completion_tokens": self._max_tokens,
            "messages": _to_openai_messages(system, messages),
            "stream": True,
        }
        if tools:
            kwargs["tools"] = _to_openai_tools(tools)

        # Tool-call fragments arrive spread across deltas, keyed by index.
        acc: dict[int, dict[str, Any]] = {}
        for chunk in self._client.chat.completions.create(**kwargs):
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                yield AIEvent(type="text", text=delta.content)
            for tcd in getattr(delta, "tool_calls", None) or []:
                slot = acc.setdefault(tcd.index, {"id": "", "name": "", "arguments": ""})
                if tcd.id:
                    slot["id"] = tcd.id
                if tcd.function and tcd.function.name:
                    slot["name"] = tcd.function.name
                if tcd.function and tcd.function.arguments:
                    slot["arguments"] += tcd.function.arguments

        for _, slot in sorted(acc.items()):
            try:
                args = json.loads(slot["arguments"]) if slot["arguments"] else {}
            except json.JSONDecodeError:
                args = {}
            yield AIEvent(
                type="tool_call",
                tool_call=ToolCall(id=slot["id"], name=slot["name"], arguments=args),
            )
        yield AIEvent(type="end")
