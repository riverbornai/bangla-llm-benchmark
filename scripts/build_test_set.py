#!/usr/bin/env python3
"""Build the MCQ test set: 50 random BnMMLU (hard) questions from each of the 41 subjects.

BnMMLU is gated on Hugging Face and is not redistributed in this repo. Request
access at https://huggingface.co/datasets/samanjoy2/BnMMLU (the authors must
approve it), then put a read token in .env as HF_TOKEN.

The draw follows the published benchmark in two steps:
  1. a 10,000-question sample of the hard subset: at least 50 per subject, the
     rest in proportion to subject size, seed 42 (scripts/sample_10k.py);
  2. --per-subject questions at random from each subject of that sample.
Step 2 was random on purpose and its question IDs are not published, so this
builds a new draw with the same design. Pass --seed to make your draw repeatable.

Usage: python scripts/build_test_set.py [--per-subject 50] [--seed N] [--out data/bnmmlu_test_set.csv]
"""

import argparse
import csv
import io
import random
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from huggingface_hub import hf_hub_download

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sample_10k import allocate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO_ID = "samanjoy2/BnMMLU"
HARD_FILE = "data/hard/bnmmlu-hard.parquet"
FIELDS = [
    "Unique_Serial",
    "subject_name",
    "question",
    "correct_answer",
    "options",
    "question_char_count",
]


def load_hard_rows() -> list[dict[str, str]]:
    """Download the hard subset (needs approved access) and return its rows as strings."""
    path = hf_hub_download(REPO_ID, HARD_FILE, repo_type="dataset")
    buf = io.StringIO()
    pd.read_parquet(path).to_csv(buf, index=False)
    buf.seek(0)
    return list(csv.DictReader(buf))


def by_subject(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """Group rows by subject_name."""
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[row["subject_name"].strip()].append(row)
    return groups


def sample_10k(
    rows: list[dict[str, str]], n: int = 10_000, seed: int = 42
) -> list[dict[str, str]]:
    """Step 1: the stratified 10,000-question sample (at least 50 per subject)."""
    groups = by_subject(rows)
    quota = allocate(groups, n, 50)
    rng = random.Random(seed)
    return [r for s, g in groups.items() for r in rng.sample(g, quota[s])]


def draw(
    rows: list[dict[str, str]], per_subject: int, seed: int
) -> list[dict[str, str]]:
    """Step 2: per_subject random questions from each subject, in a stable order."""
    rng = random.Random(seed)
    picked = []
    for subject in sorted(groups := by_subject(rows)):
        picked.extend(rng.sample(groups[subject], per_subject))
    return sorted(picked, key=lambda r: int(r["Unique_Serial"]))


def main() -> None:
    """Download BnMMLU (hard), draw the test set and write it as CSV."""
    load_dotenv()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--per-subject", type=int, default=50)
    ap.add_argument("--seed", type=int, default=None, help="default: a random seed")
    ap.add_argument("--out", default=str(ROOT / "data/bnmmlu_test_set.csv"))
    args = ap.parse_args()

    seed = (
        args.seed if args.seed is not None else random.SystemRandom().randrange(2**31)
    )
    picked = draw(sample_10k(load_hard_rows()), args.per_subject, seed)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(picked)
    subjects = len(by_subject(picked))
    print(f"wrote {len(picked)} questions ({subjects} subjects, seed {seed}) to {out}")
    print("Do not commit this file: BnMMLU must not be redistributed.")


if __name__ == "__main__":
    main()
