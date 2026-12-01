#!/usr/bin/env python3
"""Bangla function-calling benchmark: xAI Grok provider (OpenAI-compatible API), driven by config/config.jsonl.

  python src/tool/providers/grok.py --config-id grok-4.7-thinking-default-on-effort-low --limit 20

Writes runs/tool/<run_id>/xai/<model>/ with run_config.json, results.jsonl and summary.json.
Each case is one request, timed once (no retries). Rows keep the model's text and tool calls;
score them offline with function_call_report.py (--testset tools-test/dataset.jsonl).
Reasoning cannot be turned off; `effort` is reasoning.effort. Calls are only returned, never executed.
Reads XAI_API_KEY from .env.
"""

from tool_common import main
from tool_responses import ResponsesToolProvider


class GrokToolProvider(ResponsesToolProvider):
    """Sends one function-calling case to Grok through the Responses API."""

    BASE_URL = "https://api.x.ai/v1"
    KEY_ENV = "XAI_API_KEY"


if __name__ == "__main__":
    main(GrokToolProvider, __doc__ or "")
