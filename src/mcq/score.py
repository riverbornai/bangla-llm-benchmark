#!/usr/bin/env python3
"""Bangla MCQ benchmark: score saved replies against the dataset's answer column.

  python src/mcq/score.py --runs runs/mcq/*.jsonl

Scores only the questions present in each run file, so partial and --limit runs
are fine. Writes reports/mcq/report.md and reports/mcq/wrong_<run>.csv.
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

from mcq_data import LETTERS, load_mcq


def load_run(path):
    """id -> record. Runs resume by appending, so keep the last success per id (else the last error)."""
    recs = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("error") and r["id"] in recs and not recs[r["id"]].get("error"):
                continue
            recs[r["id"]] = r
    return recs


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def pct(x):
    return f"{100 * x:.1f}%"


def score_run(path, data):
    recs = load_run(path)
    unknown = [i for i in recs if i not in data]
    if unknown:
        print(
            f"WARNING: {path}: {len(unknown)} ids not in the dataset (wrong --data?), ignored",
            file=sys.stderr,
        )
    n = correct = unparsed = errors = cut = out_tokens = 0
    confusion = {g: {p: 0 for p in [*LETTERS, None]} for g in LETTERS}
    wrong = []
    for qid, r in recs.items():
        q = data.get(qid)
        if q is None:
            continue
        n += 1
        gold, pred = q["answer"], None if r.get("error") else r.get("pred")
        if r.get("error"):
            errors += 1
        elif pred is None:
            unparsed += 1
        cut += r.get("stop_reason") == "max_tokens"
        out_tokens += r.get("output_tokens") or 0
        confusion[gold][pred] += 1
        if pred == gold:
            correct += 1
        else:
            wrong.append(
                {
                    "id": qid,
                    "question": q["question"],
                    **{f"choice_{l}": c for l, c in zip(LETTERS, q["choices"])},
                    "gold": gold,
                    "pred": pred or "",
                    "reply": r.get("text", ""),
                    "stop_reason": r.get("stop_reason") or "",
                    "error": r.get("error") or "",
                }
            )
    lo, hi = wilson(correct, n)
    return {
        "tag": Path(path).stem,
        "n": n,
        "correct": correct,
        "acc": correct / n if n else 0.0,
        "lo": lo,
        "hi": hi,
        "unparsed": unparsed,
        "errors": errors,
        "cut": cut,
        "avg_out": out_tokens / n if n else 0.0,
        "confusion": confusion,
        "wrong": wrong,
    }


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--data", default="data/data/test-00000-of-00001.csv")
    ap.add_argument("--out-dir", default="reports/mcq")
    args = ap.parse_args()

    data = {q["id"]: q for q in load_mcq(args.data)}
    results = sorted((score_run(p, data) for p in args.runs), key=lambda s: -s["acc"])
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Bangla MCQ results",
        "",
        "| Run | Questions | Correct | Accuracy | 95% CI | No answer | Hit max_tokens | API errors | Avg output tokens |",
        "|---|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for s in results:
        lines.append(
            f"| {s['tag']} | {s['n']} | {s['correct']} | {pct(s['acc'])} | "
            f"{pct(s['lo'])}–{pct(s['hi'])} | {s['unparsed']} | {s['cut']} | {s['errors']} | {s['avg_out']:.0f} |"
        )
    for s in results:
        lines += [
            "",
            f"## {s['tag']}: gold (rows) vs predicted (columns)",
            "",
            "| gold | A | B | C | D | none |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for g in LETTERS:
            row = s["confusion"][g]
            lines.append(
                f"| {g} | " + " | ".join(str(row[p]) for p in [*LETTERS, None]) + " |"
            )
    report = "\n".join(lines) + "\n"
    print(report)
    (out_dir / "report.md").write_text(report, encoding="utf-8")

    for s in results:
        path = out_dir / f"wrong_{s['tag']}.csv"
        with open(
            path, "w", newline="", encoding="utf-8-sig"
        ) as f:  # BOM so Excel shows Bangla
            fields = [
                "id",
                "question",
                *(f"choice_{l}" for l in LETTERS),
                "gold",
                "pred",
                "reply",
                "stop_reason",
                "error",
            ]
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(s["wrong"])
    print(f"saved: {out_dir / 'report.md'}, wrong_*.csv")


if __name__ == "__main__":
    sys.exit(main())
