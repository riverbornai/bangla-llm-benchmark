"""Responses-API tool provider shared by OpenAI and xAI (xAI serves an OpenAI-compatible API)."""

import json
import os
import time
from typing import Any, Optional

BASE_URL_DEFAULT: Optional[str] = None  # None = the SDK default (api.openai.com)


def to_responses_input(msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert dataset messages to Responses API items (function_call / function_call_output)."""
    out: list[dict[str, Any]] = []
    pending: list[tuple[str, str]] = []
    n = 0
    for m in msgs:
        if m["role"] == "tool":
            idx = next(i for i, (nm, _) in enumerate(pending) if nm == m["name"])
            _, call_id = pending.pop(idx)
            out.append(
                {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": m["content"],
                }
            )
        elif "tool_calls" in m:
            for tc in m["tool_calls"]:
                n += 1
                call_id = f"call_{n:04d}"
                pending.append((tc["name"], call_id))
                out.append(
                    {
                        "type": "function_call",
                        "call_id": call_id,
                        "name": tc["name"],
                        "arguments": json.dumps(tc["arguments"], ensure_ascii=False),
                    }
                )
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def to_responses_tools(
    tools: list[dict[str, Any]], extra: dict[str, Any]
) -> list[dict[str, Any]]:
    """Convert nested dataset tool schemas to the Responses API's flat function format."""
    return [
        {
            "type": "function",
            "name": t["function"]["name"],
            "description": t["function"]["description"],
            "parameters": t["function"]["parameters"],
            **extra,
        }
        for t in tools
    ]


class ResponsesToolProvider:
    """Sends one function-calling case through the Responses API."""

    BASE_URL: Optional[str] = BASE_URL_DEFAULT
    KEY_ENV: str = "OPENAI_API_KEY"
    TOOL_EXTRA: dict[str, Any] = {}  # provider-specific fields added to every tool

    def __init__(
        self, cfg: dict[str, Any], meta: dict[str, Any], timeout: float = 60 * 10
    ) -> None:
        import openai

        self.client = openai.OpenAI(
            api_key=os.environ.get(self.KEY_ENV),
            base_url=self.BASE_URL,
            max_retries=0,
            timeout=timeout,
        )
        self.temperature: float | None = cfg.get("temperature")  # null: never sent
        self.kwargs: dict[str, Any] = {
            "model": cfg["model"],
            "instructions": meta["system_prompt"],
            "tools": to_responses_tools(meta["tools"], self.TOOL_EXTRA),
            "max_output_tokens": cfg["max_tokens"],
            "reasoning": {"effort": cfg["effort"]},
            "store": False,
        }
        # reasoning is controlled only by effort; "thinking" has no request field
        self.sent_flags: dict[str, Any] = {"thinking": None, "effort": cfg["effort"]}

    def __call__(self, case: dict[str, Any]) -> dict[str, Any]:
        """Run one case and return its text, tool calls, latency and token counts."""
        extra = {} if self.temperature is None else {"temperature": self.temperature}
        items = to_responses_input(case["messages"])
        t0 = time.perf_counter_ns()
        resp = self.client.responses.create(input=items, **self.kwargs, **extra)
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        u = resp.usage
        return {
            "text": resp.output_text or "",
            "calls": [
                {"name": i.name, "arguments": json.loads(i.arguments)}
                for i in resp.output
                if i.type == "function_call"
            ],
            "total_ms": total_ms,
            "input_tokens": getattr(u, "input_tokens", 0) or 0,
            "output_tokens": getattr(u, "output_tokens", 0) or 0,  # includes reasoning
            "stop_reason": getattr(resp, "status", None),
            "temperature": self.temperature,
        }
