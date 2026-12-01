#!/usr/bin/env python3
"""Bangla MCQ benchmark: Z.ai GLM provider (OpenAI-compatible chat API), driven by config/config.jsonl.

  python src/mcq/providers/glm.py --config-id glm-5.3-thinking-default-on-effort-low --limit 20

Writes runs/mcq/<run_id>/zai/<model>/ with run_config.json, results.jsonl, summary.json
and confusion_matrix.csv. Each item is one request, timed once (no retries).
glm-5.3 and glm-5.3-flash force thinking on; `effort` is reasoning_effort, omitted when the config has none.
Replies use JSON mode (response_format json_object; Z.ai has no json_schema/strict): the shape is
requested in the system prompt and parsed with a letter fallback (docs: guides/capabilities/struct-output).
File is glm.py, not zai.py: that would shadow the `zai` SDK package. Reads ZAI_API_KEY from .env.
"""

import os
import time
from typing import Any

from common import SYSTEM, build_prompt, main

BASE_URL = "https://api.z.ai/api/paas/v4/"


class GLMProvider:
    def __init__(self, cfg: dict[str, Any], timeout: float = 60 * 7) -> None:
        import openai

        self.client = openai.OpenAI(
            api_key=os.environ.get("ZAI_API_KEY"),
            base_url=BASE_URL,
            max_retries=0,
            timeout=timeout,
        )
        self.temperature = cfg.get("temperature")  # null: model rejects it, never sent
        self.kwargs: dict[str, Any] = {
            "model": cfg["model"],
            "max_tokens": cfg["max_tokens"],
            # JSON mode: Z.ai's closest equivalent of schema-enforced output (no json_schema type).
            # The shape is described in the system message and checked by read_answer client-side.
            "response_format": {"type": "json_object"},
        }
        effort = cfg.get("effort")
        if effort:
            self.kwargs["reasoning_effort"] = effort
        self.sent_flags = {"thinking": None, "effort": effort}  # forced thinking

    def __call__(self, q: dict[str, Any]) -> dict[str, Any]:
        extra = {} if self.temperature is None else {"temperature": self.temperature}
        messages = [
            {
                "role": "system",
                "content": SYSTEM + ' Reply with JSON only: {"answer": "A"}.',
            },
            {"role": "user", "content": build_prompt(q)},
        ]
        t0 = time.perf_counter_ns()
        resp = self.client.chat.completions.create(
            messages=messages, **self.kwargs, **extra
        )
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        choice = resp.choices[0]
        u = resp.usage
        return {
            "text": choice.message.content or "",
            "total_ms": total_ms,
            "input_tokens": getattr(u, "prompt_tokens", 0) or 0,
            "output_tokens": getattr(u, "completion_tokens", 0)
            or 0,  # includes reasoning tokens
            "stop_reason": choice.finish_reason,
            "temperature": self.temperature,
        }


if __name__ == "__main__":
    main(GLMProvider, __doc__ or "")
