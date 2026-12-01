#!/usr/bin/env python3
"""Bangla MCQ benchmark: xAI Grok provider (OpenAI-compatible API), driven by config/config.jsonl.

  python src/mcq/providers/grok.py --config-id grok-4.7-thinking-default-on-effort-low --limit 20

Writes runs/mcq/<run_id>/xai/<model>/ with run_config.json, results.jsonl, summary.json
and confusion_matrix.csv. Each item is one request, timed once (no retries).
Reasoning cannot be turned off; `effort` is reasoning.effort. Replies use the strict
{"answer": ...} json_schema via text.format (docs.x.ai/docs/guides/structured-outputs).
Reads XAI_API_KEY from .env.
"""

from common import main
from openai_compat import ANSWER_TEXT_FORMAT, ResponsesProvider

BASE_URL = "https://api.x.ai/v1"


class GrokProvider(ResponsesProvider):
    BASE_URL = BASE_URL
    KEY_ENV = "XAI_API_KEY"
    TEXT_FORMAT = ANSWER_TEXT_FORMAT


if __name__ == "__main__":
    main(GrokProvider, __doc__ or "")
