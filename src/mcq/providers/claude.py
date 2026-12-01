#!/usr/bin/env python3
"""Bangla MCQ benchmark: Anthropic Claude provider, driven by config/config.jsonl.

  python src/mcq/providers/claude.py --config-id claude-sonnet-5-5-thinking-off-effort-low --limit 20

Writes runs/mcq/<run_id>/anthropic/<model>/ with run_config.json, results.jsonl, summary.json
and confusion_matrix.csv. Each item is one request, timed once (no retries).
`effort` is output_config.effort. Thinking is adaptive by default; "off" is only valid for
claude-sonnet-5-5 and claude-haiku-5-5 at effort <= high. Reads ANTHROPIC_API_KEY from .env.
"""

import time
from typing import Any, Optional

from common import ANSWER_SCHEMA, SYSTEM, build_prompt, main

# The text reply is constrained to {"answer": "A".."D"} with structured outputs.
ANSWER_FORMAT = {
    "type": "json_schema",
    "schema": {**ANSWER_SCHEMA, "additionalProperties": False},
}


def thinking_param(cfg: dict[str, Any]) -> Optional[dict[str, str]]:
    """Request `thinking` field for the config: None keeps the model's default (adaptive)."""
    if cfg["thinking"] != "off":
        return None
    model = cfg["model"]
    if model.startswith("claude-sonnet-5-5"):
        return {"type": "between_tools"}  # Sonnet 5.5 rejects "disabled"
    if model.startswith("claude-haiku-5-5"):
        return {"type": "disabled"}
    raise SystemExit(f"{model} cannot turn thinking off")


class ClaudeProvider:
    def __init__(self, cfg: dict[str, Any], timeout: float = 60 * 10) -> None:
        import anthropic

        self.client = anthropic.Anthropic(max_retries=0, timeout=timeout)
        self.temperature = cfg.get("temperature")  # null: model rejects it, never sent
        self.kwargs: dict[str, Any] = {
            "model": cfg["model"],
            "max_tokens": cfg["max_tokens"],
            "system": SYSTEM,
            "output_config": {"format": ANSWER_FORMAT, "effort": cfg["effort"]},
        }
        thinking = thinking_param(cfg)
        if thinking:
            self.kwargs["thinking"] = thinking
        self.sent_flags = {"thinking": thinking, "effort": cfg["effort"]}

    def __call__(self, q: dict[str, Any]) -> dict[str, Any]:
        # the SDK has no temperature argument, so it goes in the raw body
        extra = {}
        if self.temperature is not None:
            extra["extra_body"] = {"temperature": self.temperature}
        messages = [{"role": "user", "content": build_prompt(q)}]
        t0 = time.perf_counter_ns()
        # streamed: a 32768 max_tokens is too large for a non-streaming request
        with self.client.messages.stream(
            messages=messages, **self.kwargs, **extra
        ) as stream:
            resp = stream.get_final_message()
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        return {
            "text": "".join(b.text for b in resp.content if b.type == "text"),
            "total_ms": total_ms,
            "input_tokens": resp.usage.input_tokens,
            "output_tokens": resp.usage.output_tokens,
            "stop_reason": resp.stop_reason,
            "temperature": self.temperature,
        }


if __name__ == "__main__":
    main(ClaudeProvider, __doc__ or "")
