"""Provider-agnostic AI layer.

The agent loop (``assistant.py``) speaks a single neutral vocabulary; each
concrete provider adapter translates that vocabulary to/from its official SDK's
wire format. Only one provider is live per deployment (chosen by ``ai.provider``
in YAML), so there is never cross-provider history migration — but the neutral
formats below keep the frontend and the loop identical regardless of provider.

Neutral message format (what the frontend stores and re-sends verbatim):

    {"role": "user", "content": "..."}
    {"role": "assistant", "content": "...", "tool_calls": [ToolCall, ...]}   # tool_calls optional
    {"role": "tool", "tool_call_id": "...", "name": "...", "content": "..."}

Neutral tool schema (JSON-Schema subset every provider accepts):

    {"name": "...", "description": "...",
     "parameters": {"type": "object", "properties": {...}, "required": [...]}}
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator, Protocol


@dataclass
class ToolCall:
    """A single tool invocation the model requested during a turn."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "arguments": self.arguments}


@dataclass
class AIEvent:
    """One streamed event from a provider turn.

    type == "text"      -> ``text`` holds a content delta
    type == "tool_call" -> ``tool_call`` holds a fully-parsed ToolCall
    type == "end"       -> turn finished (no payload)
    """

    type: str
    text: str = ""
    tool_call: ToolCall | None = None


class AIProvider(Protocol):
    """The one method the agent loop needs from any provider."""

    def stream_turn(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> Iterator[AIEvent]:
        """Stream one assistant turn: text deltas, then any tool calls, then end."""
        ...


def get_provider(config) -> AIProvider:
    """Instantiate the adapter named by ``config.ai.provider``.

    Imports are lazy so a deployment that only ships one provider's key never
    pays the import cost (or a missing-optional-dep error) of the others.
    """
    name = config.ai.provider
    model = config.ai.active.model
    api_key = config.ai.api_key()
    max_tokens = config.ai.max_tokens

    if name == "anthropic":
        from app.services.ai.providers.anthropic import AnthropicProvider

        return AnthropicProvider(model=model, api_key=api_key, max_tokens=max_tokens)
    if name == "openai":
        from app.services.ai.providers.openai import OpenAIProvider

        return OpenAIProvider(model=model, api_key=api_key, max_tokens=max_tokens)
    if name == "gemini":
        from app.services.ai.providers.gemini import GeminiProvider

        return GeminiProvider(model=model, api_key=api_key, max_tokens=max_tokens)
    raise ValueError(f"Unknown ai.provider: {name!r}")
