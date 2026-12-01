#!/usr/bin/env python3
"""Bangla MCQ benchmark: Google Gemini provider (google-genai), driven by config/config.jsonl.

  python src/mcq/providers/gemini.py --config-id gemini-3.8-flash-thinking-default-on-effort-low --limit 20

Writes runs/mcq/<run_id>/google/<model>/ with run_config.json, results.jsonl, summary.json
and confusion_matrix.csv. Each item is one request, timed once (no retries).
Thinking cannot be turned off on these models; `effort` is the thinking_level.
Reads GEMINI_API_KEY (or GOOGLE_API_KEY) from .env.
"""

import time
from typing import Any

from common import ANSWER_SCHEMA, SYSTEM, build_prompt, main


class GeminiProvider:
    def __init__(self, cfg: dict[str, Any], timeout: float = 60 * 10) -> None:
        from google import genai
        from google.genai import types

        self.client = genai.Client(
            http_options=types.HttpOptions(timeout=int(timeout * 1000))
        )  # GEMINI_API_KEY / GOOGLE_API_KEY
        self.model = cfg["model"]
        self.temperature = cfg.get("temperature")
        self.sent_flags = {
            "thinking": None,
            "effort": cfg["effort"],
        }  # thinking is always on: not sent
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM,
            temperature=cfg.get("temperature"),  # null = not sent
            max_output_tokens=cfg["max_tokens"],
            response_mime_type="application/json",
            response_json_schema=ANSWER_SCHEMA,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel[cfg["effort"].upper()]
            ),
        )

    def __call__(self, q: dict[str, Any]) -> dict[str, Any]:
        prompt = build_prompt(q)
        text_parts: list[str] = []
        usage: Any = None
        finish: Any = None
        t0 = time.perf_counter_ns()
        # streamed: non-streaming calls hit a server-side deadline (504 DEADLINE_EXCEEDED) when
        # high-effort thinking runs long; the chunk stream keeps the request alive.
        for chunk in self.client.models.generate_content_stream(
            model=self.model, contents=prompt, config=self.config
        ):
            if chunk.text:
                text_parts.append(chunk.text)
            if chunk.usage_metadata:  # the final chunk carries the cumulative totals
                usage = chunk.usage_metadata
            cands = chunk.candidates or []
            if cands and cands[0].finish_reason:
                finish = cands[0].finish_reason
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        in_tok = getattr(usage, "prompt_token_count", 0) or 0 if usage else 0
        out_tok = 0
        if usage:
            out_tok = (getattr(usage, "candidates_token_count", 0) or 0) + (
                getattr(usage, "thoughts_token_count", 0) or 0
            )
        return {
            "text": "".join(text_parts),
            "total_ms": total_ms,
            "input_tokens": in_tok,
            "output_tokens": out_tok,  # includes thinking tokens
            "stop_reason": str(finish) if finish else None,
            "temperature": self.temperature,
        }


if __name__ == "__main__":
    main(GeminiProvider, __doc__ or "")
