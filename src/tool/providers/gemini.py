#!/usr/bin/env python3
"""Bangla function-calling benchmark: Google Gemini provider (google-genai), driven by config/config.jsonl.

  python src/tool/providers/gemini.py --config-id gemini-3.8-flash-thinking-default-on-effort-low --limit 20

Writes runs/<run_id>/tool/google/<model>/ with run_config.json, results.jsonl and summary.json.
Each case is one request, timed once (no retries). Rows keep the model's text and tool calls;
score them offline with function_call_report.py.
Thinking cannot be turned off; `effort` is thinking_level. Calls are only returned, never executed.
Reads GEMINI_API_KEY (or GOOGLE_API_KEY) from .env.
"""

import time
from typing import Any

from tool_common import main


def to_contents(msgs: list[dict[str, Any]]) -> list[Any]:
    """Dataset messages -> Gemini Content list (user/model turns with function calls)."""
    from google.genai import types

    out: list[Any] = []
    for m in msgs:
        role = m["role"]
        if role == "user":
            out.append(
                types.Content(role="user", parts=[types.Part(text=m["content"])])
            )
        elif role == "assistant" and "tool_calls" in m:
            parts = [
                types.Part(
                    function_call=types.FunctionCall(
                        name=tc["name"], args=tc["arguments"]
                    )
                )
                for tc in m["tool_calls"]
            ]
            out.append(types.Content(role="model", parts=parts))
        elif role == "assistant":
            out.append(
                types.Content(role="model", parts=[types.Part(text=m["content"])])
            )
        elif role == "tool":
            out.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=m["name"],
                                response={"result": m["content"]},
                            )
                        )
                    ],
                )
            )
    return out


class GeminiToolProvider:
    def __init__(
        self, cfg: dict[str, Any], meta: dict[str, Any], timeout: float = 60 * 10
    ) -> None:
        from google import genai
        from google.genai import types

        self.client = genai.Client(
            http_options=types.HttpOptions(timeout=int(timeout * 1000))
        )
        self.model = cfg["model"]
        self.temperature = cfg.get("temperature")
        self.sent_flags = {"thinking": None, "effort": cfg["effort"]}

        function_declarations = [
            types.FunctionDeclaration(
                name=t["function"]["name"],
                description=t["function"]["description"],
                parameters=t["function"]["parameters"],
            )
            for t in meta["tools"]
        ]
        self.config = types.GenerateContentConfig(
            system_instruction=meta["system_prompt"],
            temperature=cfg.get("temperature"),
            max_output_tokens=cfg["max_tokens"],
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel[cfg["effort"].upper()]
            ),
            tools=[types.Tool(function_declarations=function_declarations)],
        )

    def __call__(self, case: dict[str, Any]) -> dict[str, Any]:
        contents = to_contents(case["messages"])
        text_parts: list[str] = []
        calls: list[dict[str, Any]] = []
        usage: Any = None
        finish: Any = None
        t0 = time.perf_counter_ns()
        # streamed: avoids DEADLINE_EXCEEDED on high-effort thinking runs
        for chunk in self.client.models.generate_content_stream(
            model=self.model, contents=contents, config=self.config
        ):
            if chunk.text:
                text_parts.append(chunk.text)
            if chunk.usage_metadata:
                usage = chunk.usage_metadata
            cands = chunk.candidates or []
            if cands:
                if cands[0].finish_reason:
                    finish = cands[0].finish_reason
                content = cands[0].content
                for part in content.parts if content else []:
                    fc = getattr(part, "function_call", None)
                    if fc:
                        calls.append({"name": fc.name, "arguments": dict(fc.args)})
        total_ms = (time.perf_counter_ns() - t0) / 1e6
        in_tok = getattr(usage, "prompt_token_count", 0) or 0 if usage else 0
        out_tok = 0
        if usage:
            out_tok = (getattr(usage, "candidates_token_count", 0) or 0) + (
                getattr(usage, "thoughts_token_count", 0) or 0
            )
        return {
            "text": "".join(text_parts),
            "calls": calls,
            "total_ms": total_ms,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "stop_reason": str(finish) if finish else None,
            "temperature": self.temperature,
        }


if __name__ == "__main__":
    main(
        lambda cfg, meta, timeout: GeminiToolProvider(cfg, meta, timeout), __doc__ or ""
    )
