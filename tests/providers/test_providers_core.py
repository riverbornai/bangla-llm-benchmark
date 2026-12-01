"""Shared helpers: GCS-FUSE-safe results file and non-leaking error text."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import providers_core  # noqa: E402


class ResultsFileTest(unittest.TestCase):
    def test_checkpoint_rewrites_whole_file_without_append(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.jsonl"
            rf = providers_core.ResultsFile(path, "id", every=2)
            modes: list[str] = []
            real_open = open

            def spy(file: object, mode: str = "r", *a: object, **kw: object) -> object:
                modes.append(mode)
                return real_open(file, mode, *a, **kw)

            with mock.patch("builtins.open", spy):
                rf.add({"id": "1"})
                self.assertFalse(path.exists())  # nothing written before the checkpoint
                rf.add({"id": "2"})  # 2nd add -> checkpoint
                self.assertEqual(len(path.read_text().splitlines()), 2)
                rf.add({"id": "3"})
                rf.flush()
            self.assertNotIn("a", modes)  # FUSE: no appends
            self.assertEqual(len(path.read_text().splitlines()), 3)

    def test_add_reports_checkpoint_batches(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            rf = providers_core.ResultsFile(Path(d) / "results.jsonl", "id", every=3)
            self.assertFalse(rf.add({"id": "1"}))
            self.assertFalse(rf.add({"id": "2"}))
            self.assertTrue(rf.add({"id": "3"}))  # 3rd add rewrites the file
            self.assertFalse(rf.add({"id": "4"}))

    def test_resume_replaces_error_rows(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.jsonl"
            path.write_text(
                json.dumps({"id": "1", "error": "x"})
                + "\n"
                + json.dumps({"id": "2", "error": None})
                + "\n"
            )
            rf = providers_core.ResultsFile(path, "id")
            self.assertEqual(rf.done(), {"2"})  # only ok rows are skipped
            rf.add({"id": "1", "error": None})
            rf.flush()
            rows = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(len(rows), 2)  # replaced, not duplicated
        self.assertTrue(all(r["error"] is None for r in rows))


class JobPathDefaultsTest(unittest.TestCase):
    """The Cloud Run job sets DATASET_PATH, OUTPUT_ROOT and PROVIDER_CONFIG_PATH; locally the repo paths apply."""

    def test_local_defaults(self) -> None:
        with mock.patch.dict("os.environ", clear=True):
            self.assertEqual(
                providers_core.default_config_path(), "config/config.jsonl"
            )
            self.assertEqual(providers_core.default_runs_dir(), "runs")
            self.assertEqual(
                providers_core.default_mcq_data(), "data/bnmmlu_test_set.csv"
            )

    def test_job_env_overrides(self) -> None:
        env = {
            "DATASET_PATH": "/mnt/dataset",
            "OUTPUT_ROOT": "/mnt/output",
            "PROVIDER_CONFIG_PATH": "/app/config/config.jsonl",
        }
        with mock.patch.dict("os.environ", env, clear=True):
            self.assertEqual(
                providers_core.default_config_path(), "/app/config/config.jsonl"
            )
            self.assertEqual(providers_core.default_runs_dir(), "/mnt/output/runs")
            self.assertEqual(
                providers_core.default_mcq_data(), "/mnt/dataset/bnmmlu_test_set.csv"
            )
        with mock.patch.dict(
            "os.environ", {"DATASET_PATH": "/mnt/dataset/x.csv"}, clear=True
        ):
            self.assertEqual(providers_core.default_mcq_data(), "/mnt/dataset/x.csv")


class MissingDatasetTest(unittest.TestCase):
    def test_fails_fast_with_a_clear_message_and_no_run_dir(self) -> None:
        sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
        import common

        with tempfile.TemporaryDirectory() as d:
            args = SimpleNamespace(
                config=str(ROOT / "config/config.jsonl"),
                config_id="gemini-3.8-flash-thinking-default-on-effort-low",
                data=str(Path(d) / "nope.csv"),
                run_id="x",
                runs_dir=d,
                limit=1,
                shuffle=False,
                seed=0,
                workers=1,
                timeout=1,
            )
            with self.assertRaises(SystemExit) as cm:
                common.run(args, mock.Mock())
            self.assertIn("dataset not found", str(cm.exception))
            self.assertIn("--data", str(cm.exception))
            self.assertEqual([p.name for p in Path(d).iterdir()], [])  # nothing created


class DescribeErrorTest(unittest.TestCase):
    def test_no_headers_or_full_body(self) -> None:
        resp = SimpleNamespace(
            headers={"authorization": "Bearer sk-secret", "x-request-id": "req_1"},
            text="FULL BODY",
        )
        e = Exception("Error code: 400 - {'message': 'full body dump'}")
        e.status_code, e.response = 400, resp  # type: ignore[attr-defined]
        e.body = {"message": "temperature is not supported", "debug": "x" * 5000}  # type: ignore[attr-defined]
        text = providers_core.describe_error(e)
        self.assertIn("status=400", text)
        self.assertIn("request_id=req_1", text)
        self.assertIn("temperature is not supported", text)
        for leaked in ("sk-secret", "authorization", "FULL BODY", "x" * 50):
            self.assertNotIn(leaked, text)
        self.assertLess(len(text), 500)


if __name__ == "__main__":
    unittest.main()
