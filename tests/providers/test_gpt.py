"""OpenAI GPT MCQ provider with a mocked SDK response (no network)."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
import common  # noqa: E402
import gpt  # noqa: E402

CONFIG = ROOT / "config/config.jsonl"


def fake_response() -> SimpleNamespace:
    return SimpleNamespace(
        output_text='{"answer": "A"}',
        usage=SimpleNamespace(input_tokens=70, output_tokens=30),
        status="completed",
    )


class GPTProviderTest(unittest.TestCase):
    def test_run_and_request_shape(self) -> None:
        cfg = common.load_config(CONFIG, "gpt-6-luna-thinking-off-effort-none")
        with mock.patch("openai.OpenAI") as client:
            client.return_value.responses.create.return_value = fake_response()
            with tempfile.TemporaryDirectory() as d:
                args = SimpleNamespace(
                    config=str(CONFIG),
                    config_id=cfg["config_id"],
                    data=str(ROOT / "tests/fixtures/mcq_sample.csv"),
                    run_id="t",
                    runs_dir=d,
                    limit=3,
                    shuffle=False,
                    seed=0,
                    workers=2,
                    timeout=1,
                )
                s = common.run(args, gpt.GPTProvider)
                self.assertTrue(
                    (Path(d) / "mcq/t/openai/gpt-6-luna/summary.json").exists()
                )
            kw = client.return_value.responses.create.call_args.kwargs
            self.assertIsNone(client.call_args.kwargs["base_url"])
        self.assertEqual(kw["reasoning"], {"effort": "none"})
        self.assertEqual(kw["text"]["format"]["type"], "json_schema")
        self.assertEqual(kw["temperature"], 0)
        self.assertEqual(
            (s["n"], s["total_input_tokens"], s["total_output_tokens"]), (3, 210, 90)
        )

    def test_rejected_temperature_is_not_retried(self) -> None:
        import openai

        cfg = common.load_config(CONFIG, "gpt-6-luna-thinking-off-effort-none")
        err = openai.BadRequestError(
            "Error code: 400",
            response=mock.Mock(status_code=400, headers={}, request=mock.Mock()),
            body={"message": "Unsupported parameter: 'temperature'"},
        )
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.responses.create
            create.side_effect = err
            with self.assertRaises(openai.BadRequestError):
                gpt.GPTProvider(cfg)({"question": "q", "choices": list("abcd")})
        self.assertEqual(
            create.call_count, 1
        )  # fix is "temperature": null in the config

    def test_null_temperature_is_never_sent(self) -> None:
        cfg = common.load_config(CONFIG, "gpt-6.1-sol-thinking-default-on-effort-high")
        self.assertIsNone(cfg["temperature"])
        with mock.patch("openai.OpenAI") as client:
            client.return_value.responses.create.return_value = fake_response()
            out = gpt.GPTProvider(cfg)({"question": "q", "choices": list("abcd")})
            kw = client.return_value.responses.create.call_args.kwargs
        self.assertNotIn("temperature", kw)
        self.assertIsNone(out["temperature"])


if __name__ == "__main__":
    unittest.main()
