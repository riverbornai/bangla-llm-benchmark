"""Smoke script: selection logic and a mocked run (no network)."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "smoke_configs", ROOT / "scripts/smoke_configs.py"
)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)

CONFIG = ROOT / "config/config.jsonl"


class SmokeTest(unittest.TestCase):
    def test_zai_excluded_by_default(self) -> None:
        rows = smoke.select_configs(CONFIG, smoke.DEFAULT_PROVIDERS, None)
        self.assertTrue(rows)
        self.assertNotIn("zai", {r["provider"] for r in rows})
        total = len([1 for line in CONFIG.read_text().splitlines() if line.strip()])
        zai = sum(
            json.loads(line)["provider"] == "zai"
            for line in CONFIG.read_text().splitlines()
            if line.strip()
        )
        self.assertEqual(len(rows), total - zai)

    def test_dry_run_sends_nothing(self) -> None:
        with mock.patch.object(smoke, "smoke_one") as one:
            self.assertEqual(smoke.main([]), 0)
        one.assert_not_called()

    def test_run_reports_ok_error_and_skipped(self) -> None:
        def fake_one(cfg: dict, q: dict, timeout: float) -> dict:
            if cfg["effort"] == "low":
                return {
                    "config_id": cfg["config_id"],
                    "provider": cfg["provider"],
                    "model": cfg["model"],
                    "status": "error",
                    "error": "BadRequestError status=400",
                }
            return {
                "config_id": cfg["config_id"],
                "provider": cfg["provider"],
                "model": cfg["model"],
                "status": "ok",
                "total_ms": 5.0,
                "output_tokens": 3,
            }

        with (
            tempfile.TemporaryDirectory() as d,
            mock.patch.object(smoke, "smoke_one", fake_one),
            mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x"}),
        ):
            for k in (
                "GEMINI_API_KEY",
                "GOOGLE_API_KEY",
                "OPENAI_API_KEY",
                "XAI_API_KEY",
            ):
                os.environ.pop(k, None)
            code = smoke.main(
                [
                    "--run",
                    "--out-dir",
                    d,
                    "--data",
                    str(ROOT / "tests/fixtures/mcq_sample.csv"),
                ]
            )
            rows = json.loads(next(Path(d).glob("*/smoke.json")).read_text())
        by = {r["status"] for r in rows}
        self.assertEqual(by, {"ok", "error", "skipped"})
        self.assertEqual(code, 1)  # any error -> nonzero
        self.assertTrue(
            all(r["status"] == "skipped" for r in rows if r["provider"] != "anthropic")
        )

    def test_smoke_one_never_raises(self) -> None:
        cfg = {
            "config_id": "c",
            "provider": "openai",
            "model": "m",
            "effort": "low",
            "max_tokens": 1,
            "temperature": 0,
        }
        with mock.patch.dict(
            smoke.FACTORIES, {"openai": mock.Mock(side_effect=RuntimeError("boom"))}
        ):
            r = smoke.smoke_one(cfg, {"answer": "A"}, 1)
        self.assertEqual(r["status"], "error")
        self.assertIn("RuntimeError", r["error"])


if __name__ == "__main__":
    unittest.main()
