"""One structured call to Claude: system prompt + user message -> JSON matching a schema."""

from __future__ import annotations

import json
from dataclasses import dataclass

from .config import cost_usd


@dataclass
class Reply:
    data: dict
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    stop_reason: str


class Claude:
    def __init__(self, model: str, effort: str = "low"):
        import anthropic

        self.client = anthropic.Anthropic()  # ANTHROPIC_API_KEY or `ant auth login`
        self.model = model
        self.effort = effort

    def json(self, system: str, user: str, schema: dict, max_tokens: int = 8000) -> Reply:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            # The system prompt (with the codebook) is identical on every call: cache it.
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        )
        u = response.usage
        cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
        cache_write = getattr(u, "cache_creation_input_tokens", 0) or 0
        text = "".join(b.text for b in response.content if b.type == "text")
        if response.stop_reason != "end_turn":
            raise RuntimeError(f"model stopped early: {response.stop_reason}")
        return Reply(
            data=json.loads(text),
            model=response.model,
            input_tokens=u.input_tokens + cache_read + cache_write,
            output_tokens=u.output_tokens,
            cost_usd=cost_usd(self.model, u.input_tokens, u.output_tokens, cache_read, cache_write),
            stop_reason=response.stop_reason,
        )
