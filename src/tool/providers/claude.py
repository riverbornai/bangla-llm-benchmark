#!/usr/bin/env python3
"""Bangla function-calling benchmark: Anthropic Claude provider, driven by config/config.jsonl.

  python src/tool/providers/claude.py --config-id claude-sonnet-5-5-thinking-off-effort-low --limit 20

Writes runs/<run_id>/tool/anthropic/<model>/ with run_config.json, results.jsonl and summary.json.
Each case is one request, timed once (no retries). Rows keep the model's text and tool calls;
score them offline with bangla_fc_report.py.
`effort` is output_config.effort; thinking is adaptive unless a config turns it off
(claude-sonnet-5-5 and claude-haiku-5-5 only, effort <= high). Reads ANTHROPIC_API_KEY from .env.
"""

import time
from typing import Any

from tool_common import main
from providers_core import thinking_param


def to_anthropic_messages(msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dataset messages -> Anthropic Messages API format (tool_use / tool_result blocks)."""
    out: list[dict[str, Any]] = []
    pending: list[tuple[str, str]] = []
    n = 0

    def push(role: str, blocks: list[dict[str, Any]]) -> None:
        if out and out[-1]["role"] == role:
            out[-1]["content"].extend(blocks)
        else:
            out.append({"role": role, "content": blocks})

    for m in msgs:
        r = m["role"]
        if r == "user":
            push("user", [{"type": "text", "text": m["content"]}])
        elif r == "assistant" and "tool_calls" in m:
            blocks = []
            for tc in m["tool_calls"]:
                n += 1
                tid = f"toolu_{n:04d}"
                pending.append((tc["name"], tid))
                blocks.append(
                    {
                        "type": "tool_use",
                        "id": tid,
                        "name": tc["name"],
                        "input": tc["arguments"],
                    }
                )
            push("assistant", blocks)
        elif r == "assistant":
            push("assistant", [{"type": "text", "text": m["content"]}])
        elif r == "tool":
            idx = next(i for i, (nm, _) in enumerate(pending) if nm == m["name"])
            _, tid = pending.pop(idx)
            push(
                "user",
                [{"type": "tool_result", "tool_use_id": tid, "content": m["content"]}],
            )
    return out


class ClaudeToolProvider:
    def __init__(
        self, cfg: dict[str, Any], meta: dict[str, Any], timeout: float = 60 * 10
    ) -> None:
        import anthropic

        self.client = anthropic.Anthropic(max_retries=0, timeout=timeout)
        self.temperature = cfg.get("temperature")  # null: model rejects it, never sent
        self.kwargs: dict[str, Any] = {
            "model": cfg["model"],
            "max_tokens": cfg["max_tokens"],
            "system": meta["system_prompt"],
            "tools": [
                {
                    "name": t["function"]["name"],
                    "description": t["function"]["description"],
                    "input_schema": t["function"]["parameters"],
                }
                for t in meta["tools"]
            ],
            "output_config": {"effort": cfg["effort"]},
        }
        thinking = thinking_param(cfg)
        if thinking:
            self.kwargs["thinking"] = thinking
        self.sent_flags = {"thinking": thinking, "effort": cfg["effort"]}

    def __call__(self, case: dict[str, Any]) -> dict[str, Any]:
        extra: dict[str, Any] = {}
        if self.temperature is not None:
            extra["extra_body"] = {"temperature": self.temperature}
        messages = to_anthropic_messages(case["messages"])
        t0 = time.perf_counter_ns()
        # streamed: 32768 max_tokens is too large for a non-streaming request
        with self.client.messages.stream(
            messages=messages, **self.kwargs, **extra
        ) as stream:
            resp = stream.get_final_message()
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        return {
            "text": "".join(b.text for b in resp.content if b.type == "text"),
            "calls": [
                {"name": b.name, "arguments": dict(b.input)}
                for b in resp.content
                if b.type == "tool_use"
            ],
            "total_ms": total_ms,
            "input_tokens": resp.usage.input_tokens,
            "output_tokens": resp.usage.output_tokens,
            "stop_reason": resp.stop_reason,
            "temperature": self.temperature,
        }


if __name__ == "__main__":
    main(
        lambda cfg, meta, timeout: ClaudeToolProvider(cfg, meta, timeout), __doc__ or ""
    )
