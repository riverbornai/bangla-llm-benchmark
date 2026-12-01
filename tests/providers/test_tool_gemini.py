"""Gemini tool-calling provider with a mocked SDK response (no network)."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = ROOT / "src" / "tool" / "providers"
sys.path.insert(0, str(TOOL_DIR))
import tool_common  # noqa: E402

# load by path under a unique name: src/mcq/providers also has a gemini.py
_spec = importlib.util.spec_from_file_location("tool_gemini", TOOL_DIR / "gemini.py")
tool_gemini = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool_gemini)

CONFIG = ROOT / "config/config.jsonl"
TESTSET = ROOT / "tools-test/dataset.jsonl"
TOOLS = ROOT / "tools-test/tools.json"


def fake_chunk() -> SimpleNamespace:
    fc = SimpleNamespace(name="check_balance", args={"provider": "bkash"})
    part = SimpleNamespace(text=None, function_call=fc)
    candidate = SimpleNamespace(
        finish_reason="TOOL_CALLS",
        content=SimpleNamespace(parts=[part]),
    )
    return SimpleNamespace(
        text=None,
        usage_metadata=SimpleNamespace(
            prompt_token_count=120,
            candidates_token_count=40,
            thoughts_token_count=0,
        ),
        candidates=[candidate],
    )


def make_args(config_id: str, runs_dir: str, limit: int) -> SimpleNamespace:
    return SimpleNamespace(
        config=str(CONFIG),
        config_id=config_id,
        testset=str(TESTSET),
        tools=str(TOOLS),
        categories=None,
        run_id="t",
        runs_dir=runs_dir,
        limit=limit,
        workers=2,
        timeout=1,
    )


class GeminiToolProviderTest(unittest.TestCase):
    def test_run_outputs_and_request_shape(self) -> None:
        cfg = tool_common.load_config(
            CONFIG, "gemini-3.8-flash-thinking-default-on-effort-low"
        )
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content_stream.return_value = [
                fake_chunk()
            ]
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(
                    make_args(cfg["config_id"], d, 5),
                    tool_gemini.GeminiToolProvider,
                )
                out = Path(d) / "tool/t/google/gemini-3.8-flash"
                for name in ("run_config.json", "results.jsonl", "summary.json"):
                    self.assertTrue((out / name).exists(), name)
                rc = json.loads((out / "run_config.json").read_text())
                self.assertEqual(rc["config"]["config_id"], cfg["config_id"])
                self.assertIn("region", rc["context"])
                row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
            kw = client.return_value.models.generate_content_stream.call_args.kwargs
        for key in ("id", "category", "model", "total_ms", "calls", "text"):
            self.assertIn(key, row)
        self.assertEqual(
            row["calls"],
            [{"name": "check_balance", "arguments": {"provider": "bkash"}}],
        )
        self.assertEqual(kw["model"], cfg["model"])
        self.assertEqual(
            (s["n"], s["errors"], s["total_input_tokens"], s["total_output_tokens"]),
            (5, 0, 600, 200),
        )
        self.assertIsNotNone(s["latency"]["p95_ms"])
        self.assertTrue(s["latency_by_category"])

    def test_error_row_is_not_retried(self) -> None:
        cfg = tool_common.load_config(
            CONFIG, "gemini-4-argon-thinking-default-on-effort-high"
        )
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content_stream.side_effect = (
                RuntimeError("boom")
            )
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(
                    make_args(cfg["config_id"], d, 2), tool_gemini.GeminiToolProvider
                )
            calls = client.return_value.models.generate_content_stream.call_count
        self.assertEqual((s["n"], s["errors"]), (2, 2))
        self.assertEqual(calls, 2)

    def test_multi_turn_messages_convert(self) -> None:
        msgs: list[dict[str, Any]] = [
            {"role": "user", "content": "আমার বিকাশে ব্যালেন্স দেখাও"},
            {
                "role": "assistant",
                "tool_calls": [
                    {"name": "check_balance", "arguments": {"provider": "bkash"}}
                ],
            },
            {"role": "tool", "name": "check_balance", "content": "500 টাকা"},
            {"role": "assistant", "content": "আপনার বিকাশে ৫০০ টাকা আছে।"},
        ]
        contents = tool_gemini.to_contents(msgs)
        roles = [c.role for c in contents]
        self.assertEqual(roles, ["user", "model", "user", "model"])
        # model turn has a function_call part
        fc_part = next(
            p for p in contents[1].parts if getattr(p, "function_call", None)
        )
        self.assertEqual(fc_part.function_call.name, "check_balance")
        # user turn after tool call has a function_response part
        fr_part = next(
            p for p in contents[2].parts if getattr(p, "function_response", None)
        )
        self.assertEqual(fr_part.function_response.name, "check_balance")


if __name__ == "__main__":
    unittest.main()
