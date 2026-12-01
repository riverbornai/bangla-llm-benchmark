"""Claude MCQ provider with a mocked SDK response (no network)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
import claude  # noqa: E402
import common  # noqa: E402

CONFIG = ROOT / "config/config.jsonl"


def fake_message(letter: str = "C") -> SimpleNamespace:
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=json.dumps({"answer": letter}))],
        usage=SimpleNamespace(input_tokens=90, output_tokens=50),
        stop_reason="end_turn",
    )


class ClaudeProviderTest(unittest.TestCase):
    def test_run_and_request_shape(self) -> None:
        cfg = common.load_config(CONFIG, "claude-sonnet-5-5-thinking-off-effort-low")
        with mock.patch("anthropic.Anthropic") as client:
            stream = client.return_value.messages.stream.return_value
            stream.__enter__.return_value.get_final_message.return_value = (
                fake_message()
            )
            with tempfile.TemporaryDirectory() as d:
                args = SimpleNamespace(
                    config=str(CONFIG),
                    config_id=cfg["config_id"],
                    data=str(ROOT / "tests/fixtures/mcq_sample.csv"),
                    run_id="t",
                    runs_dir=d,
                    limit=4,
                    shuffle=False,
                    seed=0,
                    workers=2,
                    timeout=1,
                )
                s = common.run(args, claude.ClaudeProvider)
                self.assertTrue(
                    (
                        Path(d)
                        / "mcq/t/anthropic/claude-sonnet-5-5/confusion_matrix.csv"
                    ).exists()
                )
            kw = client.return_value.messages.stream.call_args.kwargs
        self.assertIsNone(
            cfg["temperature"]
        )  # Claude rejects temperature (smoke run): never sent
        self.assertNotIn("extra_body", kw)
        self.assertNotIn("temperature", kw)
        self.assertEqual(kw["thinking"], {"type": "between_tools"})
        with mock.patch("anthropic.Anthropic"):  # no key needed to build the provider
            flags = claude.ClaudeProvider(cfg).sent_flags
        self.assertEqual(
            flags, {"thinking": {"type": "between_tools"}, "effort": "low"}
        )
        self.assertEqual(kw["output_config"]["effort"], "low")
        self.assertEqual(
            (s["n"], s["total_input_tokens"], s["total_output_tokens"]), (4, 360, 200)
        )

    def test_temperature_goes_in_raw_body_when_configured(self) -> None:
        cfg = {
            **common.load_config(CONFIG, "claude-sonnet-5-5-thinking-off-effort-low"),
            "temperature": 0,
        }
        with mock.patch("anthropic.Anthropic") as client:
            stream = client.return_value.messages.stream.return_value
            stream.__enter__.return_value.get_final_message.return_value = (
                fake_message()
            )
            claude.ClaudeProvider(cfg)({"question": "q", "choices": list("abcd")})
            kw = client.return_value.messages.stream.call_args.kwargs
        self.assertEqual(
            kw["extra_body"], {"temperature": 0}
        )  # the SDK has no temperature argument
        self.assertNotIn("temperature", kw)

    def test_thinking_off_unsupported(self) -> None:
        with self.assertRaises(SystemExit):
            claude.thinking_param({"model": "claude-opus-5-5", "thinking": "off"})

    def test_configs_only_target_models(self) -> None:
        targets = json.loads((ROOT / "config/target_models.json").read_text())
        for line in CONFIG.read_text().splitlines():
            c = json.loads(line)
            self.assertIn(c["model"], targets[c["provider"]])
            self.assertIn(c["temperature"], (0, None))  # null = model rejects it
            thinking_on = c["thinking"] in ("on", "default-on")
            if thinking_on or c["effort"] in ("high", "xhigh", "max"):
                self.assertEqual(c["max_tokens"], 32768, c["config_id"])


if __name__ == "__main__":
    unittest.main()
