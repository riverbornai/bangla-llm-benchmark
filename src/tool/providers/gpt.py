#!/usr/bin/env python3
"""Bangla function-calling benchmark: OpenAI GPT provider (Responses API), driven by config/config.jsonl.

  python src/tool/providers/gpt.py --config-id gpt-6-astra-thinking-default-on-effort-low --limit 20

Writes runs/tool/<run_id>/openai/<model>/ with run_config.json, results.jsonl and summary.json.
Each case is one request, timed once (no retries). Rows keep the model's text and tool calls;
score them offline with function_call_report.py (--testset tools-test/dataset.jsonl).
`effort` is reasoning.effort; "none" (gpt-6-luna and gpt-6.1-terra only) turns reasoning off.
Tools are sent with strict false: strict mode would make the dataset's optional arguments required.
Calls are only returned, never executed. File is gpt.py, not openai.py: that would shadow the SDK.
Reads OPENAI_API_KEY from .env.
"""

from typing import Any

from tool_common import main
from tool_responses import ResponsesToolProvider


class GPTToolProvider(ResponsesToolProvider):
    """Sends one function-calling case to GPT through the Responses API."""

    KEY_ENV = "OPENAI_API_KEY"
    TOOL_EXTRA: dict[str, Any] = {"strict": False}


if __name__ == "__main__":
    main(GPTToolProvider, __doc__ or "")
