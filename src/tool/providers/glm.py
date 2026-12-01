#!/usr/bin/env python3
"""Bangla function-calling benchmark: Z.ai GLM provider (OpenAI-compatible chat API), driven by config/config.jsonl.

  python src/tool/providers/glm.py --config-id glm-5.3-thinking-default-on-effort-low --limit 20

Writes runs/tool/<run_id>/zai/<model>/ with run_config.json, results.jsonl and summary.json.
Each case is one request, timed once (no retries). Rows keep the model's text and tool calls;
score them offline with function_call_report.py (--testset tools-test/dataset.jsonl).
glm-5.3 and glm-5.3-flash force thinking on, so no thinking flag is sent; `effort` is reasoning_effort
(omitted when the config has none, which means the API default). tool_choice is left at Z.ai's only
value, auto. Calls are only returned, never executed.
File is glm.py, not zai.py: that would shadow the `zai` SDK package. Reads ZAI_API_KEY from .env.
"""

import json
import os
import time
from typing import Any

from tool_common import main

BASE_URL = "https://api.z.ai/api/paas/v4/"


def to_chat_messages(system: str, msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert dataset messages to Chat Completions messages (tool_calls / tool_call_id)."""
    out: list[dict[str, Any]] = [{"role": "system", "content": system}]
    pending: list[tuple[str, str]] = []
    n = 0
    for m in msgs:
        if m["role"] == "tool":
            idx = next(i for i, (nm, _) in enumerate(pending) if nm == m["name"])
            _, call_id = pending.pop(idx)
            out.append(
                {"role": "tool", "tool_call_id": call_id, "content": m["content"]}
            )
        elif "tool_calls" in m:
            calls: list[dict[str, Any]] = []
            for tc in m["tool_calls"]:
                n += 1
                call_id = f"call_{n:04d}"
                pending.append((tc["name"], call_id))
                calls.append(
                    {
                        "id": call_id,
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(
                                tc["arguments"], ensure_ascii=False
                            ),
                        },
                    }
                )
            out.append({"role": "assistant", "content": None, "tool_calls": calls})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def parse_arguments(arguments: Any) -> dict[str, Any]:
    """Return tool arguments as a dict; Z.ai's guide shows a JSON string, its schema an object."""
    return json.loads(arguments) if isinstance(arguments, str) else dict(arguments)


class GLMToolProvider:
    """Sends one function-calling case to GLM through the Chat Completions API."""

    def __init__(
        self, cfg: dict[str, Any], meta: dict[str, Any], timeout: float = 60 * 10
    ) -> None:
        import openai

        self.client = openai.OpenAI(
            api_key=os.environ.get("ZAI_API_KEY"),
            base_url=BASE_URL,
            max_retries=0,
            timeout=timeout,
        )
        self.temperature: float | None = cfg.get("temperature")  # null: never sent
        self.system: str = meta["system_prompt"]
        self.kwargs: dict[str, Any] = {
            "model": cfg["model"],
            "max_tokens": cfg["max_tokens"],
            "tools": meta["tools"],
        }
        effort = cfg.get("effort")
        if effort:
            self.kwargs["reasoning_effort"] = effort
        # thinking is forced on for these models, so it is never sent
        self.sent_flags: dict[str, Any] = {"thinking": None, "effort": effort}

    def __call__(self, case: dict[str, Any]) -> dict[str, Any]:
        """Run one case and return its text, tool calls, latency and token counts."""
        extra = {} if self.temperature is None else {"temperature": self.temperature}
        messages = to_chat_messages(self.system, case["messages"])
        t0 = time.perf_counter_ns()
        resp = self.client.chat.completions.create(
            messages=messages, **self.kwargs, **extra
        )
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        choice = resp.choices[0]
        u = resp.usage
        return {
            "text": choice.message.content or "",
            "calls": [
                {
                    "name": tc.function.name,
                    "arguments": parse_arguments(tc.function.arguments),
                }
                for tc in choice.message.tool_calls or []
            ],
            "total_ms": total_ms,
            "input_tokens": getattr(u, "prompt_tokens", 0) or 0,
            "output_tokens": getattr(u, "completion_tokens", 0) or 0,
            "stop_reason": choice.finish_reason,
            "temperature": self.temperature,
        }


if __name__ == "__main__":
    main(GLMToolProvider, __doc__ or "")
