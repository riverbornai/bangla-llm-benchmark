"""Claude tool-calling provider with a mocked SDK response (no network)."""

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

# load by path under a unique name: src/mcq/providers also has a claude.py
_spec = importlib.util.spec_from_file_location("tool_claude", TOOL_DIR / "claude.py")
tool_claude = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool_claude)

CONFIG = ROOT / "config/config.jsonl"
TESTSET = ROOT / "tools-test/dataset.jsonl"
TOOLS = ROOT / "tools-test/tools.json"


def fake_message() -> SimpleNamespace:
    return SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="ঠিক আছে"),
            SimpleNamespace(
                type="tool_use", name="check_balance", input={"provider": "bkash"}
            ),
        ],
        usage=SimpleNamespace(input_tokens=120, output_tokens=40),
        stop_reason="tool_use",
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


class ClaudeToolProviderTest(unittest.TestCase):
    def test_run_outputs_and_request_shape(self) -> None:
        cfg = tool_common.load_config(
            CONFIG, "claude-sonnet-5-5-thinking-off-effort-low"
        )
        with mock.patch("anthropic.Anthropic") as client:
            stream = client.return_value.messages.stream.return_value
            stream.__enter__.return_value.get_final_message.return_value = (
                fake_message()
            )
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(
                    make_args(cfg["config_id"], d, 5), tool_claude.ClaudeToolProvider
                )
                out = Path(d) / "tool/t/anthropic/claude-sonnet-5-5"
                for name in ("run_config.json", "results.jsonl", "summary.json"):
                    self.assertTrue((out / name).exists(), name)
                rc = json.loads((out / "run_config.json").read_text())
                self.assertEqual(rc["config"]["config_id"], cfg["config_id"])
                self.assertEqual(
                    rc["request_flags"]["thinking"], {"type": "between_tools"}
                )
                self.assertIn("region", rc["context"])
                row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
            kw = client.return_value.messages.stream.call_args.kwargs
        for key in ("id", "category", "model", "total_ms", "calls", "text"):
            self.assertIn(key, row)
        self.assertEqual(
            row["calls"],
            [{"name": "check_balance", "arguments": {"provider": "bkash"}}],
        )
        # temperature is null for all anthropic configs: never sent
        self.assertNotIn("extra_body", kw)
        self.assertEqual(kw["output_config"], {"effort": "low"})
        self.assertEqual(
            (s["n"], s["errors"], s["total_input_tokens"], s["total_output_tokens"]),
            (5, 0, 600, 200),
        )
        self.assertIsNotNone(s["latency"]["p95_ms"])
        self.assertTrue(s["latency_by_category"])

    def test_error_row_is_not_retried(self) -> None:
        cfg = tool_common.load_config(
            CONFIG, "claude-opus-5-5-thinking-default-on-effort-high"
        )
        with mock.patch("anthropic.Anthropic") as client:
            client.return_value.messages.stream.side_effect = RuntimeError("boom")
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(
                    make_args(cfg["config_id"], d, 2), tool_claude.ClaudeToolProvider
                )
            calls = client.return_value.messages.stream.call_count
        self.assertEqual((s["n"], s["errors"]), (2, 2))
        self.assertEqual(calls, 2)

    def test_multi_turn_messages_convert(self) -> None:
        msgs: list[dict[str, Any]] = [
            {"role": "user", "content": "বিকাশে ব্যালেন্স দেখাও"},
            {
                "role": "assistant",
                "tool_calls": [
                    {"name": "check_balance", "arguments": {"provider": "bkash"}}
                ],
            },
            {"role": "tool", "name": "check_balance", "content": "500 টাকা"},
            {"role": "assistant", "content": "আপনার বিকাশে ৫০০ টাকা আছে।"},
        ]
        converted = tool_claude.to_anthropic_messages(msgs)
        roles = [m["role"] for m in converted]
        self.assertEqual(roles, ["user", "assistant", "user", "assistant"])
        # assistant turn has a tool_use block
        tool_use = next(b for b in converted[1]["content"] if b["type"] == "tool_use")
        self.assertEqual(tool_use["name"], "check_balance")
        # user turn has a tool_result block
        tool_result = next(
            b for b in converted[2]["content"] if b["type"] == "tool_result"
        )
        self.assertEqual(tool_result["tool_use_id"], tool_use["id"])


if __name__ == "__main__":
    unittest.main()
