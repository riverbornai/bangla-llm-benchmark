"""Every config in config/config.jsonl, through its provider with a mocked SDK: flags actually sent."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
MCQ_DIR = ROOT / "src/mcq/providers"
TOOL_DIR = ROOT / "src/tool/providers"
sys.path.insert(0, str(TOOL_DIR))
sys.path.insert(0, str(MCQ_DIR))


def _load(name: str, path: Path) -> Any:
    # load by path under a unique name: mcq/ and tool/providers have same-named modules
    # (gemini.py, claude.py), and a plain `import gemini` would poison sys.modules for
    # every later test file in the same pytest session.
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mcq_claude = _load("mcq_claude", MCQ_DIR / "claude.py")
tool_claude = _load("tool_claude", TOOL_DIR / "claude.py")
mcq_gemini = _load("mcq_gemini", MCQ_DIR / "gemini.py")
tool_gemini = _load("tool_gemini", TOOL_DIR / "gemini.py")
mcq_glm = _load("mcq_glm", MCQ_DIR / "glm.py")
mcq_gpt = _load("mcq_gpt", MCQ_DIR / "gpt.py")
mcq_grok = _load("mcq_grok", MCQ_DIR / "grok.py")

CONFIGS = [
    json.loads(line)
    for line in (ROOT / "config/config.jsonl").read_text().splitlines()
    if line.strip()
]
Q = {
    "id": "1",
    "subject_name": "s",
    "question": "q",
    "choices": list("abcd"),
    "answer": "A",
}
CLAUDE_OFF = {
    "claude-sonnet-5-5": {"type": "between_tools"},
    "claude-haiku-5-5": {"type": "disabled"},
}


def claude_msg() -> SimpleNamespace:
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text='{"answer": "A"}')],
        usage=SimpleNamespace(input_tokens=1, output_tokens=1),
        stop_reason="end_turn",
    )


class AllConfigsTest(unittest.TestCase):
    def test_contract_fields_for_every_config(self) -> None:
        targets = json.loads((ROOT / "config/target_models.json").read_text())
        ids = [c["config_id"] for c in CONFIGS]
        self.assertEqual(len(ids), len(set(ids)))
        for c in CONFIGS:
            self.assertIn(c["model"], targets[c["provider"]], c["config_id"])
            self.assertIn(c["temperature"], (0, None), c["config_id"])
            if c["thinking"] in ("on", "default-on") or c["effort"] in ("high", "max"):
                self.assertEqual(c["max_tokens"], 32768, c["config_id"])
        self.assertEqual({c["provider"] for c in CONFIGS}, set(targets))

    def test_temperature_matches_smoke_run(self) -> None:
        """Configs that a real request rejected must be null; accepted ones must still send 0."""
        smoke = ROOT / "runs/smoke/20261028T085401Z/smoke.json"
        if not smoke.exists():
            self.skipTest("smoke results not present")
        by_id = {c["config_id"]: c for c in CONFIGS}
        for r in json.loads(smoke.read_text()):
            c = by_id[r["config_id"]]
            if r["status"] == "error" and "temperature" in r["error"].lower():
                self.assertIsNone(c["temperature"], c["config_id"])
            elif r["status"] == "ok" and r["temperature"] == 0:
                self.assertEqual(c["temperature"], 0, c["config_id"])

    def test_every_config_sends_the_right_request(self) -> None:
        for c in CONFIGS:
            with self.subTest(config_id=c["config_id"]):
                getattr(self, f"_check_{c['provider']}")(c)

    # ------------------------------------------------------------------ providers
    def _check_google(self, c: dict[str, Any]) -> None:
        resp = SimpleNamespace(
            text='{"answer": "A"}',
            candidates=[SimpleNamespace(finish_reason="STOP")],
            usage_metadata=SimpleNamespace(
                prompt_token_count=1, candidates_token_count=1, thoughts_token_count=0
            ),
        )
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content_stream.return_value = [resp]
            p = mcq_gemini.GeminiProvider(c)
            p(Q)
            cfg = client.return_value.models.generate_content_stream.call_args.kwargs[
                "config"
            ]
        self.assertEqual(cfg.thinking_config.thinking_level.name, c["effort"].upper())
        self.assertEqual(cfg.max_output_tokens, c["max_tokens"])
        self.assertEqual(cfg.temperature, c["temperature"])
        self.assertEqual(
            p.sent_flags, {"thinking": None, "effort": c["effort"]}
        )  # thinking always on

    def _check_anthropic(self, c: dict[str, Any]) -> None:
        with mock.patch("anthropic.Anthropic") as client:
            stream = client.return_value.messages.stream.return_value
            stream.__enter__.return_value.get_final_message.return_value = claude_msg()
            p = mcq_claude.ClaudeProvider(c)
            p(Q)
            kw = client.return_value.messages.stream.call_args.kwargs
        want_thinking = CLAUDE_OFF[c["model"]] if c["thinking"] == "off" else None
        self.assertEqual(kw.get("thinking"), want_thinking)
        self.assertEqual(kw["output_config"]["effort"], c["effort"])
        self.assertEqual(kw["max_tokens"], c["max_tokens"])
        self.assertEqual(
            kw.get("extra_body"),
            None if c["temperature"] is None else {"temperature": 0},
        )
        self.assertEqual(
            p.sent_flags, {"thinking": want_thinking, "effort": c["effort"]}
        )

    def _check_openai(self, c: dict[str, Any]) -> None:
        self._check_responses(mcq_gpt.GPTProvider, c, structured=True)

    def _check_xai(self, c: dict[str, Any]) -> None:
        self._check_responses(mcq_grok.GrokProvider, c, structured=True)

    def _check_responses(self, cls: Any, c: dict[str, Any], structured: bool) -> None:
        resp = SimpleNamespace(
            output_text='{"answer": "A"}',
            usage=SimpleNamespace(input_tokens=1, output_tokens=1),
            status="completed",
        )
        with mock.patch("openai.OpenAI") as client:
            client.return_value.responses.create.return_value = resp
            p = cls(c)
            p(Q)
            kw = client.return_value.responses.create.call_args.kwargs
        self.assertEqual(kw["reasoning"], {"effort": c["effort"]})
        self.assertEqual(kw["max_output_tokens"], c["max_tokens"])
        self.assertEqual(kw.get("temperature"), c["temperature"])
        self.assertEqual("temperature" in kw, c["temperature"] is not None)
        self.assertEqual("text" in kw, structured)
        self.assertEqual(p.sent_flags, {"thinking": None, "effort": c["effort"]})

    def _check_zai(self, c: dict[str, Any]) -> None:
        resp = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="A"), finish_reason="stop"
                )
            ],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
        )
        with mock.patch("openai.OpenAI") as client:
            client.return_value.chat.completions.create.return_value = resp
            p = mcq_glm.GLMProvider(c)
            p(Q)
            kw = client.return_value.chat.completions.create.call_args.kwargs
        self.assertNotIn("reasoning", kw)
        self.assertNotIn("thinking", kw)
        self.assertEqual(kw["response_format"], {"type": "json_object"})
        self.assertEqual(kw["max_tokens"], c["max_tokens"])
        self.assertEqual("temperature" in kw, c["temperature"] is not None)
        self.assertEqual(kw.get("reasoning_effort"), c["effort"])
        self.assertEqual("reasoning_effort" in kw, c["effort"] is not None)
        self.assertEqual(p.sent_flags, {"thinking": None, "effort": c["effort"]})


if __name__ == "__main__":
    unittest.main()
