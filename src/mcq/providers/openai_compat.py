"""Responses-API provider shared by OpenAI and xAI (xAI serves an OpenAI-compatible API)."""

import os
import time
from typing import Any, Optional

from common import ANSWER_SCHEMA, SYSTEM, build_prompt

# Shared by OpenAI and xAI: strict {"answer": "A".."D"} schema on the Responses API.
ANSWER_TEXT_FORMAT = {
    "type": "json_schema",
    "name": "answer",
    "schema": {**ANSWER_SCHEMA, "additionalProperties": False},
    "strict": True,
}


class ResponsesProvider:
    BASE_URL: Optional[str] = None  # None = the SDK default (api.openai.com)
    KEY_ENV: str = "OPENAI_API_KEY"
    TEXT_FORMAT: Optional[dict[str, Any]] = (
        None  # structured output, if the endpoint supports it
    )

    def __init__(self, cfg: dict[str, Any], timeout: float = 60 * 10) -> None:
        import openai

        self.client = openai.OpenAI(
            api_key=os.environ.get(self.KEY_ENV),
            base_url=self.BASE_URL,
            max_retries=0,
            timeout=timeout,
        )
        self.temperature = cfg.get("temperature")  # null: model rejects it, never sent
        self.kwargs: dict[str, Any] = {
            "model": cfg["model"],
            "instructions": SYSTEM,
            "max_output_tokens": cfg["max_tokens"],
            "reasoning": {"effort": cfg["effort"]},
            "store": False,
        }
        if self.TEXT_FORMAT:
            self.kwargs["text"] = {"format": self.TEXT_FORMAT}
        # reasoning is always on for these models; "thinking" has no request field
        self.sent_flags = {"thinking": None, "effort": cfg["effort"]}

    def __call__(self, q: dict[str, Any]) -> dict[str, Any]:
        extra = {} if self.temperature is None else {"temperature": self.temperature}
        prompt = build_prompt(q)
        t0 = time.perf_counter_ns()
        resp = self.client.responses.create(input=prompt, **self.kwargs, **extra)
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        u = resp.usage
        return {
            "text": resp.output_text or "",
            "total_ms": total_ms,
            "input_tokens": getattr(u, "input_tokens", 0) or 0,
            "output_tokens": getattr(u, "output_tokens", 0)
            or 0,  # includes reasoning tokens
            "stop_reason": getattr(resp, "status", None),
            "temperature": self.temperature,
        }
