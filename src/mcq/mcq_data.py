"""Shared helpers for the Bangla MCQ benchmark: load the CSV and parse a model's letter reply."""

import ast
import csv
import re

LETTERS = "ABCD"
BN_LETTERS = {"ক": "A", "খ": "B", "গ": "C", "ঘ": "D"}

# `choices` is a NumPy-style list repr: "['opt 1' 'opt 2' ...]" (no commas, may wrap lines)
_QUOTED = re.compile(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", re.S)
_EN = re.compile(r"(?<![A-Za-z])([ABCD])(?![A-Za-z])")
_BN = re.compile(r"(?<![ঀ-৿])([কখগঘ])(?![ঀ-৿])")


def parse_choices(raw):
    return [ast.literal_eval(tok).strip() for tok in _QUOTED.findall(raw)]


def load_mcq(path):
    """CSV with columns id, question, choices, answer -> list of dicts (choices as a list)."""
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            choices = parse_choices(r["choices"])
            if len(choices) != 4:
                raise ValueError(f"{r['id']}: expected 4 choices, got {len(choices)}")
            rows.append(
                {
                    "id": r["id"],
                    "question": r["question"].strip(),
                    "choices": choices,
                    "answer": r["answer"].strip().upper(),
                }
            )
    return rows


def parse_letter(text):
    """First standalone A-D (or Bangla ক-ঘ) in the reply, else None."""
    hits = [(m.start(), m.group(1)) for m in _EN.finditer(text or "")]
    hits += [(m.start(), BN_LETTERS[m.group(1)]) for m in _BN.finditer(text or "")]
    return min(hits)[1] if hits else None


def load_bnmmlu(path):
    """data/bnmmlu_test_set.csv: Unique_Serial, subject_name, question, correct_answer (a-d), options."""
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            choices = parse_choices(r["options"])
            if len(choices) != 4:
                raise ValueError(
                    f"{r['Unique_Serial']}: expected 4 options, got {len(choices)}"
                )
            rows.append(
                {
                    "id": r["Unique_Serial"],
                    "subject_name": r["subject_name"],
                    "question": r["question"].strip(),
                    "choices": choices,
                    "answer": r["correct_answer"].strip().upper(),
                }
            )
    return rows
