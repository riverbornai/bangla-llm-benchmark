"""Grok MCQ provider with a mocked SDK response (no network)."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
import common  # noqa: E402
import grok  # noqa: E402

CONFIG = ROOT / "config/config.jsonl"


def fake_response(text: str = '{"answer": "D"}') -> SimpleNamespace:
    return SimpleNamespace(
        output_text=text,
        usage=SimpleNamespace(input_tokens=80, output_tokens=60),
        status="completed",
    )


class GrokProviderTest(unittest.TestCase):
    def test_run_and_request_shape(self) -> None:
        cfg = common.load_config(CONFIG, "grok-4.7-thinking-default-on-effort-high")
        with mock.patch("openai.OpenAI") as client:
            client.return_value.responses.create.return_value = fake_response()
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
                s = common.run(args, grok.GrokProvider)
                out = Path(d) / "mcq/t/xai/grok-4.7"
                self.assertTrue((out / "confusion_matrix.csv").exists())
            kw = client.return_value.responses.create.call_args.kwargs
            self.assertEqual(client.call_args.kwargs["base_url"], grok.BASE_URL)
        self.assertEqual(kw["temperature"], 0)
        self.assertEqual(kw["reasoning"], {"effort": "high"})
        self.assertEqual(
            kw["text"]["format"]["type"], "json_schema"
        )  # grok-4.7 supports it
        self.assertTrue(kw["text"]["format"]["strict"])
        self.assertEqual(kw["max_output_tokens"], 32768)
        self.assertEqual(
            (s["n"], s["total_input_tokens"], s["total_output_tokens"]), (4, 320, 240)
        )


if __name__ == "__main__":
    unittest.main()
