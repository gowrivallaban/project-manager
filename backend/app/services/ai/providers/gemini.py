"""Google Gemini (google-genai) adapter.

Gemini has no tool-call IDs and matches function responses by name, so we
synthesize stable neutral IDs (``{name}-{n}``) and convert tool results back to
``function_response`` parts keyed by the neutral tool ``name``.
"""

from __future__ import annotations

import json
from typing import Any, Iterator

from app.services.ai.providers.base import AIEvent, ToolCall


def _to_gemini_contents(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    contents: list[dict[str, Any]] = []
    for msg in messages:
        role = msg["role"]
        if role == "user":
            contents.append({"role": "user", "parts": [{"text": msg.get("content", "")}]})
        elif role == "assistant":
            parts: list[dict[str, Any]] = []
            if msg.get("content"):
                parts.append({"text": msg["content"]})
            for tc in msg.get("tool_calls", []):
                parts.append({"function_call": {"name": tc["name"], "args": tc.get("arguments", {})}})
            contents.append({"role": "model", "parts": parts})
        elif role == "tool":
            # function_response bodies must be JSON objects.
            content = msg.get("content", "")
            try:
                response = json.loads(content)
                if not isinstance(response, dict):
                    response = {"result": response}
            except (json.JSONDecodeError, TypeError):
                response = {"result": content}
            contents.append(
                {
                    "role": "user",
                    "parts": [
                        {"function_response": {"name": msg.get("name", ""), "response": response}}
                    ],
                }
            )
    return contents


def _to_gemini_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "function_declarations": [
                {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}
                for t in tools
            ]
        }
    ]


class GeminiProvider:
    def __init__(self, model: str, api_key: str, max_tokens: int):
        from google import genai

        self._genai = genai
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._max_tokens = max_tokens

    def stream_turn(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> Iterator[AIEvent]:
        config: dict[str, Any] = {
            "system_instruction": system,
            "max_output_tokens": self._max_tokens,
        }
        if tools:
            config["tools"] = _to_gemini_tools(tools)

        calls: list[ToolCall] = []
        counter = 0
        stream = self._client.models.generate_content_stream(
            model=self._model,
            contents=_to_gemini_contents(messages),
            config=config,
        )
        for chunk in stream:
            for candidate in getattr(chunk, "candidates", None) or []:
                content = getattr(candidate, "content", None)
                for part in getattr(content, "parts", None) or []:
                    if getattr(part, "text", None):
                        yield AIEvent(type="text", text=part.text)
                    fc = getattr(part, "function_call", None)
                    if fc is not None:
                        counter += 1
                        args = dict(fc.args) if fc.args else {}
                        calls.append(ToolCall(id=f"{fc.name}-{counter}", name=fc.name, arguments=args))

        for tc in calls:
            yield AIEvent(type="tool_call", tool_call=tc)
        yield AIEvent(type="end")
