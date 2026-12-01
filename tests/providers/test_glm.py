"""Z.ai GLM MCQ provider with a mocked SDK response (no network)."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
import common  # noqa: E402
import glm  # noqa: E402

CONFIG = ROOT / "config/config.jsonl"


def fake_completion() -> SimpleNamespace:
    return SimpleNamespace(
        choices=[
            SimpleNamespace(message=SimpleNamespace(content="B"), finish_reason="stop")
        ],
        usage=SimpleNamespace(prompt_tokens=60, completion_tokens=20),
    )


class GLMProviderTest(unittest.TestCase):
    def test_run_and_request_shape(self) -> None:
        cfg = common.load_config(CONFIG, "glm-5.3-thinking-default-on")
        with mock.patch("openai.OpenAI") as client:
            client.return_value.chat.completions.create.return_value = fake_completion()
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
                s = common.run(args, glm.GLMProvider)
                self.assertTrue(
                    (Path(d) / "mcq/t/zai/glm-5.3/confusion_matrix.csv").exists()
                )
            kw = client.return_value.chat.completions.create.call_args.kwargs
            self.assertEqual(client.call_args.kwargs["base_url"], glm.BASE_URL)
        self.assertEqual((kw["temperature"], kw["max_tokens"]), (0, 32768))
        self.assertEqual(
            kw["response_format"], {"type": "json_object"}
        )  # Z.ai: no json_schema
        self.assertIn('{"answer": "A"}', kw["messages"][0]["content"])
        self.assertNotIn("reasoning", kw)
        self.assertEqual(
            (s["n"], s["total_input_tokens"], s["total_output_tokens"]), (3, 180, 60)
        )

    def test_flags_not_sent_and_rejection_not_retried(self) -> None:
        import openai

        cfg = common.load_config(CONFIG, "glm-5.3-flash-thinking-default-on")
        self.assertIsNone(cfg["effort"])
        err = openai.BadRequestError(
            "Error code: 400",
            response=mock.Mock(status_code=400, headers={}, request=mock.Mock()),
            body={"error": "temperature not supported"},
        )
        with mock.patch("openai.OpenAI") as client:
            create = client.return_value.chat.completions.create
            create.side_effect = err
            provider = glm.GLMProvider(cfg)
            with self.assertRaises(openai.BadRequestError):
                provider({"question": "q", "choices": list("abcd")})
        self.assertEqual(create.call_count, 1)  # no retry within a run
        self.assertEqual(provider.sent_flags, {"thinking": None, "effort": None})


if __name__ == "__main__":
    unittest.main()
