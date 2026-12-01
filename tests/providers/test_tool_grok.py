"""Grok tool-calling provider with a mocked SDK response (no network)."""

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
import tool_responses  # noqa: E402

# load by path under a unique name: src/mcq/providers also has a grok.py
_spec = importlib.util.spec_from_file_location("tool_grok", TOOL_DIR / "grok.py")
tool_grok: Any = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool_grok)

CONFIG = ROOT / "config/config.jsonl"
TESTSET = ROOT / "tools-test/dataset.jsonl"
TOOLS = ROOT / "tools-test/tools.json"
LOW = "grok-4.7-thinking-default-on-effort-low"


def fake_response() -> SimpleNamespace:
    """A Responses API result with a reasoning item, then one function call."""
    return SimpleNamespace(
        output_text="ঠিক আছে",
        output=[
            SimpleNamespace(type="reasoning"),
            SimpleNamespace(
                type="function_call",
                name="check_balance",
                arguments='{"provider": "bkash"}',
                call_id="call_1",
            ),
        ],
        usage=SimpleNamespace(input_tokens=200, output_tokens=80),
        status="completed",
    )


def make_args(config_id: str, runs_dir: str, limit: int) -> SimpleNamespace:
    """Build the arguments the harness normally reads from the command line."""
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


class GrokToolProviderTest(unittest.TestCase):
    def test_run_outputs_and_request_shape(self) -> None:
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.return_value = fake_response()
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(make_args(LOW, d, 5), tool_grok.GrokToolProvider)
                out = Path(d) / "tool/t/xai/grok-4.7"
                for name in ("run_config.json", "results.jsonl", "summary.json"):
                    self.assertTrue((out / name).exists(), name)
                rc = json.loads((out / "run_config.json").read_text())
                row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
            kw = create.call_args.kwargs
            init_kw = client.call_args.kwargs
        self.assertEqual(rc["config"]["config_id"], LOW)
        self.assertEqual(rc["request_flags"], {"thinking": None, "effort": "low"})
        self.assertEqual(
            row["calls"],
            [{"name": "check_balance", "arguments": {"provider": "bkash"}}],
        )
        for key in ("id", "category", "model", "total_ms", "calls", "text"):
            self.assertIn(key, row)
        self.assertEqual(init_kw["base_url"], "https://api.x.ai/v1")
        self.assertEqual(init_kw["max_retries"], 0)
        self.assertEqual(kw["model"], "grok-4.7")
        self.assertEqual(kw["reasoning"], {"effort": "low"})
        self.assertEqual(kw["temperature"], 0)
        self.assertEqual(kw["max_output_tokens"], 32768)
        self.assertEqual(len(kw["tools"]), 11)
        self.assertEqual(
            set(kw["tools"][0]), {"type", "name", "description", "parameters"}
        )
        self.assertNotIn("thinking", kw)
        self.assertEqual(
            (s["n"], s["errors"], s["total_input_tokens"], s["total_output_tokens"]),
            (5, 0, 1000, 400),
        )

    def test_null_temperature_is_not_sent(self) -> None:
        cfg = tool_common.load_config(CONFIG, LOW) | {"temperature": None}
        meta = json.loads(TOOLS.read_text(encoding="utf-8"))
        case = {"messages": [{"role": "user", "content": "হ্যালো"}]}
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.return_value = fake_response()
            tool_grok.GrokToolProvider(cfg, meta)(case)
        self.assertNotIn("temperature", create.call_args.kwargs)

    def test_error_row_is_not_retried(self) -> None:
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.side_effect = RuntimeError("boom")
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(make_args(LOW, d, 2), tool_grok.GrokToolProvider)
        self.assertEqual((s["n"], s["errors"]), (2, 2))
        self.assertEqual(create.call_count, 2)  # one request per case

    def test_multi_turn_messages_convert(self) -> None:
        msgs = [
            {"role": "user", "content": "ব্যালেন্স"},
            {
                "role": "assistant",
                "tool_calls": [
                    {"name": "a", "arguments": {"x": "১"}},
                    {"name": "b", "arguments": {}},
                ],
            },
            {"role": "tool", "name": "b", "content": "B"},
            {"role": "tool", "name": "a", "content": "A"},
            {"role": "assistant", "content": "ঠিক আছে"},
        ]
        items = tool_responses.to_responses_input(msgs)
        self.assertEqual(items[0], {"role": "user", "content": "ব্যালেন্স"})
        self.assertEqual(items[1]["arguments"], '{"x": "১"}')
        self.assertEqual(
            [(i["call_id"], i["output"]) for i in items[3:5]],
            [(items[2]["call_id"], "B"), (items[1]["call_id"], "A")],
        )
        self.assertEqual(items[5], {"role": "assistant", "content": "ঠিক আছে"})

    def test_every_dataset_case_converts(self) -> None:
        for case in tool_common.load_jsonl(TESTSET):
            with self.subTest(case=case["id"]):
                self.assertTrue(tool_responses.to_responses_input(case["messages"]))


if __name__ == "__main__":
    unittest.main()
