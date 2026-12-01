"""GLM tool-calling provider with a mocked SDK response (no network)."""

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

# load by path under a unique name: src/mcq/providers also has a glm.py
_spec = importlib.util.spec_from_file_location("tool_glm", TOOL_DIR / "glm.py")
tool_glm: Any = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool_glm)

CONFIG = ROOT / "config/config.jsonl"
TESTSET = ROOT / "tools-test/dataset.jsonl"
TOOLS = ROOT / "tools-test/tools.json"
LOW = "glm-5.3-thinking-default-on-effort-low"
NO_EFFORT = "glm-5.3-thinking-default-on"


def fake_response(arguments: Any = '{"provider": "bkash"}') -> SimpleNamespace:
    """A Chat Completions result holding one tool call and no text."""
    call = SimpleNamespace(
        id="call_1",
        type="function",
        function=SimpleNamespace(name="check_balance", arguments=arguments),
    )
    message = SimpleNamespace(content=None, tool_calls=[call])
    return SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason="tool_calls")],
        usage=SimpleNamespace(prompt_tokens=200, completion_tokens=80),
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


def run_one(config_id: str, response: SimpleNamespace) -> tuple[Any, dict[str, Any]]:
    """Call the provider once with a mocked client; return it and its result."""
    cfg = tool_common.load_config(CONFIG, config_id)
    meta = json.loads(TOOLS.read_text(encoding="utf-8"))
    with mock.patch("openai.OpenAI") as client:
        create = client.return_value.chat.completions.create
        create.return_value = response
        provider = tool_glm.GLMToolProvider(cfg, meta)
        result = provider({"messages": [{"role": "user", "content": "হ্যালো"}]})
    return create, result


class GLMToolProviderTest(unittest.TestCase):
    def test_run_outputs_and_request_shape(self) -> None:
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.chat.completions.create
            create.return_value = fake_response()
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(make_args(LOW, d, 5), tool_glm.GLMToolProvider)
                out = Path(d) / "tool/t/zai/glm-5.3"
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
        self.assertEqual(row["text"], "")
        self.assertEqual(init_kw["base_url"], "https://api.z.ai/api/paas/v4/")
        self.assertEqual(init_kw["max_retries"], 0)
        self.assertEqual(kw["model"], "glm-5.3")
        self.assertEqual(kw["reasoning_effort"], "low")
        self.assertEqual(kw["temperature"], 0)
        self.assertEqual(kw["max_tokens"], 32768)
        self.assertEqual(len(kw["tools"]), 11)
        self.assertEqual(kw["messages"][0]["role"], "system")
        self.assertNotIn("thinking", kw)
        self.assertNotIn("tool_choice", kw)
        self.assertEqual(
            (s["n"], s["errors"], s["total_input_tokens"], s["total_output_tokens"]),
            (5, 0, 1000, 400),
        )

    def test_config_without_effort_sends_none(self) -> None:
        create, _ = run_one(NO_EFFORT, fake_response())
        self.assertNotIn("reasoning_effort", create.call_args.kwargs)

    def test_arguments_may_arrive_as_an_object(self) -> None:
        _, result = run_one(LOW, fake_response(arguments={"provider": "nagad"}))
        self.assertEqual(result["calls"][0]["arguments"], {"provider": "nagad"})

    def test_error_row_is_not_retried(self) -> None:
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.chat.completions.create
            create.side_effect = RuntimeError("boom")
            with tempfile.TemporaryDirectory() as d:
                s = tool_common.run(make_args(LOW, d, 2), tool_glm.GLMToolProvider)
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
        out = tool_glm.to_chat_messages("sys", msgs)
        self.assertEqual(out[0], {"role": "system", "content": "sys"})
        calls = out[2]["tool_calls"]
        self.assertEqual(calls[0]["function"]["arguments"], '{"x": "১"}')
        self.assertEqual(
            [(m["tool_call_id"], m["content"]) for m in out[3:5]],
            [(calls[1]["id"], "B"), (calls[0]["id"], "A")],
        )
        self.assertEqual(out[5], {"role": "assistant", "content": "ঠিক আছে"})

    def test_every_dataset_case_converts(self) -> None:
        for case in tool_common.load_jsonl(TESTSET):
            with self.subTest(case=case["id"]):
                self.assertTrue(tool_glm.to_chat_messages("s", case["messages"]))


if __name__ == "__main__":
    unittest.main()
