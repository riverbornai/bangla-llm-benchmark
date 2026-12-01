"""Tool-call LLM judge: backend choice and request shape per provider, with mocked clients (no network)."""

import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
# load by path under a unique name: src/mcq also has a report.py
_spec = importlib.util.spec_from_file_location(
    "tool_report", ROOT / "src" / "tool" / "report.py"
)
tool_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool_report)

CASE: dict[str, Any] = {
    "id": "c1",
    "messages": [{"role": "user", "content": "টাকা পাঠাও"}],
}
REC: dict[str, Any] = {"text": "কত টাকা পাঠাবেন?", "calls": []}
VERDICT = '{"pass": true, "reason": "asks for the amount"}'


def make_judge(
    model: str, client: Any, cache_dir: str, effort: str | None = None
) -> Any:
    """Build a Judge whose API client is replaced by `client`."""
    with mock.patch.object(tool_report.Judge, "_make_client", return_value=client):
        return tool_report.Judge(model, Path(cache_dir) / "cache.json", effort)


class TestJudgeBackend(unittest.TestCase):
    def test_prefixes(self) -> None:
        self.assertEqual(tool_report.judge_backend("claude-sonnet-5-5"), "anthropic")
        self.assertEqual(tool_report.judge_backend("gemini-4-argon"), "google")
        self.assertEqual(tool_report.judge_backend("gpt-6-astra"), "openai")
        self.assertEqual(tool_report.judge_backend("grok-4.7"), "xai")

    def test_unknown_model_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tool_report.judge_backend("glm-5.3")


class TestJudgeAsk(unittest.TestCase):
    def test_gemini_sends_thinking_level(self) -> None:
        client = mock.MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(text=VERDICT)
        with tempfile.TemporaryDirectory() as d:
            judge = make_judge("gemini-4-argon", client, d, effort="high")
            res = judge.ask("clarify", CASE, REC, "asks for the amount")
        self.assertEqual(res, {"pass": True, "reason": "asks for the amount"})
        cfg = client.models.generate_content.call_args.kwargs["config"]
        self.assertEqual(cfg.thinking_config.thinking_level.name, "HIGH")

    def test_openai_sends_reasoning_effort_and_caches(self) -> None:
        client = mock.MagicMock()
        client.responses.create.return_value = SimpleNamespace(output_text=VERDICT)
        with tempfile.TemporaryDirectory() as d:
            judge = make_judge("gpt-6-astra", client, d, effort="high")
            judge.ask("clarify", CASE, REC, "asks for the amount")
            judge.ask(
                "clarify", CASE, REC, "asks for the amount"
            )  # second call comes from the cache
        client.responses.create.assert_called_once()
        self.assertEqual(
            client.responses.create.call_args.kwargs["reasoning"], {"effort": "high"}
        )

    def test_claude_without_effort_sends_no_output_config(self) -> None:
        client = mock.MagicMock()
        client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text=VERDICT)]
        )
        with tempfile.TemporaryDirectory() as d:
            make_judge("claude-sonnet-5-5", client, d).ask("clarify", CASE, REC, "asks")
        self.assertNotIn("output_config", client.messages.create.call_args.kwargs)

    def test_unparseable_reply_fails(self) -> None:
        client = mock.MagicMock()
        client.responses.create.return_value = SimpleNamespace(output_text="not json")
        with tempfile.TemporaryDirectory() as d:
            res = make_judge("gpt-6.1-sol", client, d).ask("clarify", CASE, REC, "asks")
        self.assertFalse(res["pass"])


if __name__ == "__main__":
    unittest.main()
