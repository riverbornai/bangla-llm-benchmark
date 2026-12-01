"""build_test_set: the two-step draw, tested on made-up rows (no download)."""

import importlib.util
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location(
    "build_test_set", ROOT / "scripts/build_test_set.py"
)
bts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bts)


def fake_rows(subjects: int = 41, per_subject: int = 300) -> list[dict[str, str]]:
    """Made-up rows: subject i has per_subject + i questions."""
    rows, serial = [], 0
    for s in range(subjects):
        for _ in range(per_subject + s):
            serial += 1
            rows.append({"Unique_Serial": str(serial), "subject_name": f"S{s:02d}"})
    return rows


class BuildTestSetTest(unittest.TestCase):
    def test_sample_10k_keeps_every_subject(self) -> None:
        sample = bts.sample_10k(fake_rows())
        self.assertEqual(len(sample), 10_000)
        self.assertGreaterEqual(
            min(Counter(r["subject_name"] for r in sample).values()), 50
        )

    def test_draw_is_50_per_subject_and_repeatable_with_a_seed(self) -> None:
        sample = bts.sample_10k(fake_rows())
        a = bts.draw(sample, 50, seed=7)
        self.assertEqual(len(a), 2050)
        self.assertEqual(set(Counter(r["subject_name"] for r in a).values()), {50})
        self.assertEqual(a, bts.draw(sample, 50, seed=7))
        self.assertNotEqual(a, bts.draw(sample, 50, seed=8))


if __name__ == "__main__":
    unittest.main()
