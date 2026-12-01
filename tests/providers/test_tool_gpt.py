"""GPT tool-calling provider with a mocked SDK response (no network)."""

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

# load by path under a unique name: src/mcq/providers also has a gpt.py
_spec = importlib.util.spec_from_file_location("tool_gpt", TOOL_DIR / "gpt.py")
tool_gpt: Any = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool_gpt)

CONFIG = ROOT / "config/config.jsonl"
TESTSET = ROOT / "tools-test/dataset.jsonl"
TOOLS = ROOT / "tools-test/tools.json"
SOL_LOW = "gpt-6.1-sol-thinking-default-on-effort-low"
LUNA_NONE = "gpt-6-luna-thinking-off-effort-none"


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


class GPTToolProviderTest(unittest.TestCase):
    def test_run_outputs_and_request_shape(self) -> None:
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.return_value = fake_response()
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(make_args(SOL_LOW, d, 5), tool_gpt.GPTToolProvider)
                out = Path(d) / "tool/t/openai/gpt-6.1-sol"
                for name in ("run_config.json", "results.jsonl", "summary.json"):
                    self.assertTrue((out / name).exists(), name)
                rc = json.loads((out / "run_config.json").read_text())
                row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
            kw = create.call_args.kwargs
            init_kw = client.call_args.kwargs
        self.assertEqual(rc["config"]["config_id"], SOL_LOW)
        self.assertEqual(rc["request_flags"], {"thinking": None, "effort": "low"})
        self.assertEqual(
            row["calls"],
            [{"name": "check_balance", "arguments": {"provider": "bkash"}}],
        )
        self.assertIsNone(init_kw["base_url"])
        self.assertEqual(init_kw["max_retries"], 0)
        self.assertEqual(kw["model"], "gpt-6.1-sol")
        self.assertEqual(kw["reasoning"], {"effort": "low"})
        self.assertEqual(kw["max_output_tokens"], 32768)
        self.assertNotIn("temperature", kw)  # null in this config
        self.assertEqual(len(kw["tools"]), 11)
        self.assertEqual(
            set(kw["tools"][0]),
            {"type", "name", "description", "parameters", "strict"},
        )
        self.assertTrue(all(t["strict"] is False for t in kw["tools"]))
        self.assertEqual(
            (s["n"], s["errors"], s["total_input_tokens"], s["total_output_tokens"]),
            (5, 0, 1000, 400),
        )

    def test_effort_none_config_sends_temperature(self) -> None:
        cfg = tool_common.load_config(CONFIG, LUNA_NONE)
        meta = json.loads(TOOLS.read_text(encoding="utf-8"))
        case = {"messages": [{"role": "user", "content": "হ্যালো"}]}
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.return_value = fake_response()
            provider = tool_gpt.GPTToolProvider(cfg, meta)
            provider(case)
        kw = create.call_args.kwargs
        self.assertEqual(kw["reasoning"], {"effort": "none"})
        self.assertEqual(kw["temperature"], 0)
        self.assertEqual(kw["max_output_tokens"], 8192)
        self.assertEqual(provider.sent_flags, {"thinking": None, "effort": "none"})

    def test_error_row_is_not_retried(self) -> None:
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.side_effect = RuntimeError("boom")
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(make_args(SOL_LOW, d, 2), tool_gpt.GPTToolProvider)
        self.assertEqual((s["n"], s["errors"]), (2, 2))
        self.assertEqual(create.call_count, 2)  # one request per case


if __name__ == "__main__":
    unittest.main()
