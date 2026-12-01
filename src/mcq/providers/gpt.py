#!/usr/bin/env python3
"""Bangla MCQ benchmark: OpenAI GPT provider (Responses API), driven by config/config.jsonl.

  python src/mcq/providers/gpt.py --config-id gpt-6-astra-thinking-default-on-effort-low --limit 20

Writes runs/mcq/<run_id>/openai/<model>/ with run_config.json, results.jsonl, summary.json
and confusion_matrix.csv. Each item is one request, timed once (no retries).
`effort` is reasoning.effort; "none" (gpt-6-luna only) turns reasoning off. Reads OPENAI_API_KEY from .env.
"""

from common import main
from openai_compat import ANSWER_TEXT_FORMAT, ResponsesProvider


class GPTProvider(ResponsesProvider):
    KEY_ENV = "OPENAI_API_KEY"
    TEXT_FORMAT = ANSWER_TEXT_FORMAT


if __name__ == "__main__":
    main(GPTProvider, __doc__ or "")
