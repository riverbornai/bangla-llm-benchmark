"""Gemini MCQ provider with a mocked SDK response (no network)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
import common  # noqa: E402
import gemini  # noqa: E402

CONFIG = ROOT / "config/config.jsonl"


def fake_stream(letter: str = "B") -> list[SimpleNamespace]:
    """Two chunks: text split across them, usage/finish on the last (as the real API sends)."""
    return [
        SimpleNamespace(text='{"ans', usage_metadata=None, candidates=None),
        SimpleNamespace(
            text=f'wer": "{letter}"}}',
            usage_metadata=SimpleNamespace(
                prompt_token_count=100,
                candidates_token_count=3,
                thoughts_token_count=40,
            ),
            candidates=[SimpleNamespace(finish_reason="STOP")],
        ),
    ]
    return SimpleNamespace(
        text=json.dumps({"answer": letter}),
        usage_metadata=SimpleNamespace(
            prompt_token_count=100, candidates_token_count=3, thoughts_token_count=40
        ),
        candidates=[SimpleNamespace(finish_reason="STOP")],
    )


class GeminiProviderTest(unittest.TestCase):
    def test_run_writes_outputs(self) -> None:
        cfg = common.load_config(
            CONFIG, "gemini-3.8-flash-thinking-default-on-effort-low"
        )
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content_stream.return_value = (
                fake_stream()
            )
            with tempfile.TemporaryDirectory() as d:
                args = SimpleNamespace(
                    config=str(CONFIG),
                    config_id=cfg["config_id"],
                    data=str(ROOT / "tests/fixtures/mcq_sample.csv"),
                    run_id="t",
                    runs_dir=d,
                    limit=5,
                    shuffle=False,
                    seed=0,
                    workers=2,
                    timeout=1,
                )
                s = common.run(args, gemini.GeminiProvider)
                out = Path(d) / "mcq/t/google/gemini-3.8-flash"
                for name in (
                    "run_config.json",
                    "results.jsonl",
                    "summary.json",
                    "confusion_matrix.csv",
                ):
                    self.assertTrue((out / name).exists(), name)
                rc = json.loads((out / "run_config.json").read_text())
                self.assertEqual(rc["config"]["config_id"], cfg["config_id"])
                self.assertEqual(
                    rc["request_flags"], {"thinking": None, "effort": "low"}
                )
                row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
                self.assertIn("total_ms", row)
                self.assertIn("subject_name", row)
        self.assertEqual(s["n"], 5)
        self.assertEqual(s["total_output_tokens"], 5 * 43)
        self.assertIsNotNone(s["latency"]["p95_ms"])

    def test_percentile(self) -> None:
        self.assertEqual(common.percentile(list(range(1, 101)), 90), 90)


if __name__ == "__main__":
    unittest.main()
