#!/usr/bin/env python3
"""Pick N questions with a guaranteed minimum per category, and drop failure_ratio.

Each subject_name first gets min(size, --min-per-cat) questions. The remaining
slots up to N are shared out in proportion to category size (largest-remainder
rounding, capped at each category's size), so the total is exactly N.
Rows are chosen at random with a fixed seed.

Usage: python3 sample_10k.py [csv_path] [--n 10000] [--min-per-cat 50] [--seed 42] [--out new.csv]
"""

import argparse
import csv
import random
from collections import defaultdict


def allocate(by_cat, n, min_per_cat):
    """Return {category: quota} with floor = min_per_cat, total = n."""
    quota = {c: min(len(r), min_per_cat) for c, r in by_cat.items()}
    remaining = n - sum(quota.values())
    if remaining < 0:
        raise SystemExit(
            f"--min-per-cat {min_per_cat} across {len(by_cat)} categories needs "
            f"{sum(quota.values())} rows, which is more than --n {n}"
        )

    while remaining > 0:
        open_cats = [c for c in by_cat if quota[c] < len(by_cat[c])]
        if not open_cats:
            break
        weight = sum(len(by_cat[c]) for c in open_cats)
        exact = {c: remaining * len(by_cat[c]) / weight for c in open_cats}
        add = {c: min(int(exact[c]), len(by_cat[c]) - quota[c]) for c in open_cats}
        left = remaining - sum(add.values())
        # hand out the leftover to the biggest fractions that still have room
        for c in sorted(
            open_cats, key=lambda c: exact[c] - int(exact[c]), reverse=True
        ):
            if left == 0:
                break
            if quota[c] + add[c] < len(by_cat[c]):
                add[c] += 1
                left -= 1
        for c in open_cats:
            quota[c] += add[c]
        remaining = n - sum(quota.values())
    return quota


def main():
    parser = argparse.ArgumentParser(
        description="Stratified sample by subject_name with a per-category minimum"
    )
    parser.add_argument("csv_path", nargs="?", default="bnmmlu-hard.csv")
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument(
        "--min-per-cat", type=int, default=50, help="minimum questions per category"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="bnmmlu-hard-10k.csv")
    args = parser.parse_args()

    # utf-8-sig strips the BOM on read and writes one on save, so Excel shows Bengali correctly
    with open(args.csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = [c for c in reader.fieldnames if c != "failure_ratio"]
        rows = list(reader)

    total = len(rows)
    if args.n > total:
        raise SystemExit(f"Asked for {args.n} rows but the file has only {total}")

    by_cat = defaultdict(list)
    for row in rows:
        by_cat[(row.get("subject_name") or "").strip() or "(blank)"].append(row)

    quota = allocate(by_cat, args.n, args.min_per_cat)

    rng = random.Random(args.seed)
    picked = []
    for c, cat_rows in by_cat.items():
        picked.extend(rng.sample(cat_rows, quota[c]))

    # keep the original file order
    order = {id(r): i for i, r in enumerate(rows)}
    picked.sort(key=lambda r: order[id(r)])

    # renumber so the serials run 1..N instead of keeping gaps up to the original total
    for i, row in enumerate(picked, 1):
        row["Unique_Serial"] = str(i)

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(picked)

    print(f"{'Category':<45} {'Original':>8} {'Picked':>7}")
    print("-" * 62)
    for c in sorted(by_cat, key=lambda c: -len(by_cat[c])):
        note = "  (all rows, below min)" if len(by_cat[c]) < args.min_per_cat else ""
        print(f"{c:<45} {len(by_cat[c]):>8} {quota[c]:>7}{note}")
    print("-" * 62)
    print(f"{'Total':<45} {total:>8} {len(picked):>7}")
    print(
        f"\nCategories: {len(by_cat)} | Min per category: {args.min_per_cat} | Columns: {', '.join(fields)}"
    )
    print(f"Saved to {args.out}")


if __name__ == "__main__":
    main()
