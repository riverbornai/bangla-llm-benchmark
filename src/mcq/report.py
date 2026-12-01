#!/usr/bin/env python3
"""
Benchmark analysis: accuracy and latency (p50/p90/p95) for every model run,
with accuracy grouped into 6 categories.

Usage:
    python3 src/mcq/report.py --runs /path/to/runs
    python src/mcq/report.py --runs mcq-run --out-dir results/data
    python3 src/mcq/report.py        # runs dir = the folder one level above this one

Reads   <runs>/<config_id>/mcq/<provider>/<model>/summary.json
Writes  <out-dir>/mcq_overall.csv, mcq_category_accuracy.csv   (default out-dir: results/data/)
Only the Python standard library is used.
"""

import argparse
import csv
import glob
import html
import json
import os
import sys

# ---------------------------------------------------------------------------
# 6 categories: Sciences, Bengali + 4 more. Every subject in the dataset maps
# to exactly one category; unknown subjects fall into "Other" with a warning.
# ---------------------------------------------------------------------------
CATEGORIES = {
    "Sciences": [
        "Agricultural Sciences",
        "Cell Biology & Genetics",
        "Conceptual Physics (basic laws)",
        "Ecology & Environmental Biology",
        "General Science",
        "Human Biology & Anatomy",
        "Inorganic Chemistry",
        "Mechanics",
        "Organic Chemistry",
        "Physical & Analytical Chemistry",
        "Relativity & Modern Physics",
        "Thermodynamics & Electromagnetism",
    ],
    "Bengali": [
        "Bengali Language & Syntax",
        "Bengali Literature",
        "Bengali Poetry",
    ],
    "Math & Logic": [
        "Algebra & Number Theory",
        "Calculus & Analysis",
        "Elementary Mathematics",
        "Statistics: Probability & Inference",
        "Formal Logic",
        "Critical Thinking",
    ],
    "Technology": [
        "AI & Data Science Basics",
        "Networking & Security",
        "Programming & Algorithms",
    ],
    "Business & Economics": [
        "Banking & Investment",
        "Business Strategy & Management",
        "Corporate Finance",
        "Economics",
        "Entrepreneurship",
        "Financial Accounting",
        "Production & Operations",
    ],
    "Humanities & Social": [
        "Behavioral Psychology",
        "Cognitive Psychology",
        "Civics & Governance",
        "Comparative Religion",
        "Geography",
        "Global Facts & Current Affairs",
        "History & Culture (Bangladesh/World basics)",
        "Miscellaneous GK (sports, arts, pop culture)",
        "Moral & Ethical Studies",
        "Social Work & Welfare",
    ],
}
DEFAULT_OUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "results",
    "data",
)
CATEGORY_ORDER = list(CATEGORIES)
SUBJECT_TO_CATEGORY = {s: c for c, subs in CATEGORIES.items() for s in subs}

# Runs that answered less than this share of questions are flagged.
LOW_COVERAGE = 0.95

# ---------------------------------------------------------------------------
# API pricing in USD per 1M tokens: model -> (input, output).
# Keys must match the "model" field in summary.json. Standard processing
# rates; cached input is not used because summary.json has no cached count.
# Models missing here show "-" for cost.
# ---------------------------------------------------------------------------
PRICING = {
    # OpenAI
    "gpt-6-astra": (10.00, 50.00),
    "gpt-6.1-sol": (2.00, 10.00),
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-6-luna": (0.10, 0.50),
    # Zhipu AI (GLM)
    "glm-5.3": (1.40, 4.40),
    "glm-5.3-flash": (0.15, 0.50),
    # xAI
    "grok-4.7": (2.00, 6.00),
    # Google
    "gemini-4-argon": (2.00, 10.00),
    "gemini-3.8-flash": (0.75, 3.75),
    # Anthropic
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_runs(runs_dir):
    """Read every summary.json into a flat dict per run.

    summary.json fields used:
      n, errors, correct, accuracy          -> overall accuracy
      latency.p50_ms / p90_ms / p95_ms      -> overall latency
      accuracy_by_subject                   -> per-subject accuracy (on answered)
      latency_by_subject[s].n               -> answered count, used as weight
    """
    runs = {}
    unknown_subjects = set()
    pattern = os.path.join(runs_dir, "*", "mcq", "*", "*", "summary.json")
    for path in sorted(glob.glob(pattern)):
        config_id = os.path.relpath(path, runs_dir).split(os.sep)[0]
        try:
            with open(path, encoding="utf-8") as f:
                s = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"  ! skipped {config_id}: {exc}", file=sys.stderr)
            continue

        n, errors, correct = s["n"], s.get("errors", 0), s["correct"]
        answered = n - errors
        lat = s.get("latency", {})

        # Category accuracy = answered-weighted mean of subject accuracies,
        # i.e. correct / answered within the category.
        cat_correct, cat_answered = {}, {}
        lat_by_subj = s.get("latency_by_subject", {})
        for subj, acc in s.get("accuracy_by_subject", {}).items():
            cat = SUBJECT_TO_CATEGORY.get(subj)
            if cat is None:
                unknown_subjects.add(subj)
                cat = "Other"
            w = lat_by_subj.get(subj, {}).get("n", 0)
            cat_correct[cat] = cat_correct.get(cat, 0) + acc * w
            cat_answered[cat] = cat_answered.get(cat, 0) + w

        # Cost = input_tokens/1M * input_price + output_tokens/1M * output_price
        tok_in = s.get("total_input_tokens")
        tok_out = s.get("total_output_tokens")
        price = PRICING.get(s.get("model"))
        cost = None
        if price and tok_in is not None and tok_out is not None:
            cost = tok_in / 1e6 * price[0] + tok_out / 1e6 * price[1]

        runs[config_id] = {
            "n": n,
            "errors": errors,
            "coverage": answered / n if n else 0.0,
            "accuracy": correct / answered if answered else None,
            "summary_accuracy": s.get("accuracy"),
            "p50": lat.get("p50_ms"),
            "p90": lat.get("p90_ms"),
            "p95": lat.get("p95_ms"),
            "tok_in": tok_in,
            "tok_out": tok_out,
            "cost": cost,
            "cat": {
                c: cat_correct[c] / cat_answered[c]
                for c in cat_answered
                if cat_answered[c]
            },
        }

    if unknown_subjects:
        print(
            f"  ! subjects not mapped to a category (-> Other): "
            f"{sorted(unknown_subjects)}",
            file=sys.stderr,
        )
        if "Other" not in CATEGORY_ORDER:
            CATEGORY_ORDER.append("Other")
    return runs


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------
def pct(x, digits=1):
    return "-" if x is None else f"{x * 100:.{digits}f}%"


def ms(x):
    return "-" if x is None else f"{x:,.0f}"


def sec(x):
    """Milliseconds shown as seconds."""
    return "-" if x is None else f"{x / 1000:,.2f}"


def usd(x):
    return "-" if x is None else f"${x:,.2f}"


def r(x, d=4):
    return "" if x is None else round(x, d)


def print_table(title, header, rows):
    widths = [
        max(len(str(h)), *(len(str(row[i])) for row in rows))
        for i, h in enumerate(header)
    ]
    line = "  ".join("-" * w for w in widths)
    print(f"\n=== {title} ===")
    print("  ".join(str(h).ljust(w) for h, w in zip(header, widths)))
    print(line)
    for row in rows:
        print(
            "  ".join(
                str(c).ljust(w) if i == 0 else str(c).rjust(w)
                for i, (c, w) in enumerate(zip(row, widths))
            )
        )


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
def analyze(runs, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    ids = sorted(runs, key=lambda c: -(runs[c]["summary_accuracy"] or 0))
    cats = [c for c in CATEGORY_ORDER if any(c in runs[i]["cat"] for i in ids)]

    # Low-coverage runs never set the "best" row: a few lucky answers
    # would make it meaningless.
    ref = [i for i in ids if runs[i]["coverage"] >= LOW_COVERAGE] or ids
    best_cat = {c: max(runs[i]["cat"].get(c, 0) for i in ref) for c in cats}

    # ---- 1. overall leaderboard ------------------------------------------
    header = [
        "config_id",
        "questions",
        "api_errors",
        "coverage",
        "accuracy_answered_only",
        "accuracy_all_questions",
        "latency_p50_ms",
        "latency_p90_s",
        "latency_p95_s",
        "input_tokens",
        "output_tokens",
        "cost_usd",
    ]
    csv_rows, tty_rows = [], []
    for i in ids:
        x = runs[i]
        p90_s = x["p90"] / 1000 if x["p90"] is not None else None
        p95_s = x["p95"] / 1000 if x["p95"] is not None else None
        csv_rows.append(
            [
                i,
                x["n"],
                x["errors"],
                r(x["coverage"]),
                r(x["accuracy"]),
                r(x["summary_accuracy"]),
                r(x["p50"], 1),
                r(p90_s, 2),
                r(p95_s, 2),
                x["tok_in"],
                x["tok_out"],
                r(x["cost"]),
            ]
        )
        tty_rows.append(
            [
                i,
                x["errors"],
                pct(x["summary_accuracy"]),
                ms(x["p50"]),
                sec(x["p90"]),
                sec(x["p95"]),
                usd(x["cost"]),
            ]
        )
    write_csv(os.path.join(out_dir, "mcq_report.csv"), header, csv_rows)
    print_table(
        "Overall leaderboard",
        ["Model", "Errors", "Accuracy", "p50 (ms)", "p90 (s)", "p95 (s)", "Cost (USD)"],
        tty_rows,
    )
    print(
        "\nAccuracy = summary.json 'accuracy' (correct / all questions,"
        " API errors counted wrong)"
    )
    print(
        "Cost = input tokens x input price + output tokens x output price"
        " (PRICING in analyze.py, per 1M tokens; '-' = no price set)"
    )

    # ---- 2. accuracy per category ----------------------------------------
    acc_rows, tty = [], []
    for i in ids:
        acc_rows.append([i] + [r(runs[i]["cat"].get(c)) for c in cats])
        tty.append([i] + [pct(runs[i]["cat"].get(c)) for c in cats])
    write_csv(
        os.path.join(out_dir, "mcq_category_accuracy.csv"),
        ["config_id"] + cats,
        acc_rows,
    )
    print_table("Accuracy by category", ["config_id"] + cats, tty)

    # ---- 3. HTML report ---------------------------------------------------
    # write_html(os.path.join(out_dir, "report.html"), runs, ids, cats,
    #            best_cat)
    print(f"\nWrote mcq_overall.csv and mcq_category_accuracy.csv to {out_dir}")


# ---------------------------------------------------------------------------
# HTML report (self-contained, no external assets)
# ---------------------------------------------------------------------------
def heat(a, lo, hi):
    """Background colour for an accuracy cell: red (lo) -> green (hi)."""
    if a is None:
        return ""
    t = 0.5 if hi == lo else max(0.0, min(1.0, (a - lo) / (hi - lo)))
    hue = int(t * 130)
    return f"background:hsl({hue} 65% var(--heat-l))"


def write_html(path, runs, ids, cats, best_cat):
    e = html.escape
    all_acc = [v for i in ids for v in runs[i]["cat"].values()]
    lo, hi = min(all_acc), max(all_acc)
    max_p50 = max(runs[i]["p50"] or 0 for i in ids)

    def row_overall(i):
        x = runs[i]
        w_acc = (x["summary_accuracy"] or 0) * 100
        w_lat = (x["p50"] or 0) / max_p50 * 100 if max_p50 else 0
        return (
            f"<tr><td class=name>{e(i)}</td>"
            f"<td class=num>{x['errors']}</td>"
            f"<td><div class=bar><span style='width:{w_acc:.1f}%'></span>"
            f"</div>{pct(x['summary_accuracy'])}</td>"
            f"<td><div class='bar lat'><span style='width:{w_lat:.1f}%'>"
            f"</span></div>{ms(x['p50'])}</td>"
            f"<td class=num>{sec(x['p90'])}</td>"
            f"<td class=num>{sec(x['p95'])}</td>"
            f"<td class=num>{usd(x['cost'])}</td></tr>"
        )

    def row_cat(i):
        cells = []
        for c in cats:
            a = runs[i]["cat"].get(c)
            cells.append(
                "<td>-</td>"
                if a is None
                else f"<td class=num style='{heat(a, lo, hi)}'>" f"{pct(a)}</td>"
            )
        return f"<tr><td class=name>{e(i)}</td>{''.join(cells)}</tr>"

    cat_head = "".join(f"<th>{e(c)}</th>" for c in cats)
    best_row = "".join(f"<td class=num>{pct(best_cat[c])}</td>" for c in cats)

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Benchmark Gap Report</title>
<style>
:root {{ --bg:#fafaf9; --fg:#1c1917; --muted:#78716c; --line:#e7e5e4;
  --card:#fff; --bar:#2563eb; --lat:#d97706; --heat-l:82%; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#1c1917; --fg:#f5f5f4;
  --muted:#a8a29e; --line:#44403c; --card:#292524; --bar:#60a5fa;
  --lat:#fbbf24; --heat-l:28%; }} }}
* {{ box-sizing:border-box }}
body {{ margin:0; padding:24px 16px; background:var(--bg); color:var(--fg);
  font:14px/1.45 system-ui,-apple-system,sans-serif }}
main {{ max-width:1200px; margin:0 auto }}
h1 {{ font-size:22px; margin:0 0 4px }} h2 {{ font-size:16px; margin:32px 0 8px }}
p.sub {{ color:var(--muted); margin:0 0 16px }}
.wrap {{ overflow-x:auto; background:var(--card); border:1px solid var(--line);
  border-radius:8px }}
table {{ border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums }}
th,td {{ padding:6px 10px; border-bottom:1px solid var(--line); text-align:left;
  white-space:nowrap }}
th {{ font-weight:600; color:var(--muted); font-size:12px }}
th.num {{ text-align:right }}
td.num {{ text-align:right }} td.name {{ font-family:ui-monospace,monospace;
  font-size:12px }}
.bar {{ display:inline-block; width:120px; height:8px; background:var(--line);
  border-radius:4px; margin-right:8px; vertical-align:middle; overflow:hidden }}
.bar span {{ display:block; height:100%; background:var(--bar) }}
.bar.lat span {{ background:var(--lat) }}
</style></head><body><main>
<h1>Benchmark Gap Report</h1>
<p class=sub>{len(ids)} runs · data from summary.json.
<b>Accuracy</b> = the "accuracy" in summary.json (correct ÷ all questions,
API errors counted wrong). Category accuracy is on answered questions. Runs
that answered under {LOW_COVERAGE:.0%} of questions are not used for the
"best" row. <b>Cost</b> = input/output tokens × PRICING (USD per 1M tokens);
"-" means no price is set for that model.</p>

<h2>Overall</h2>
<div class=wrap><table>
<tr><th>Model</th><th class=num>Errors</th><th>Accuracy</th>
<th>Latency p50 (ms)</th><th class=num>Latency p90 (s)</th>
<th class=num>Latency p95 (s)</th><th class=num>Cost (USD)</th></tr>
{''.join(row_overall(i) for i in ids)}
</table></div>

<h2>Accuracy by category</h2>
<div class=wrap><table><tr><th>config</th>{cat_head}</tr>
{''.join(row_cat(i) for i in ids)}
<tr><td class=name><b>best</b></td>{best_row}</tr>
</table></div>
</main></body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument(
        "--runs",
        default=os.path.dirname(here),
        help="folder containing the run folders",
    )
    ap.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help="where to write the CSVs (default: %(default)s)",
    )
    args = ap.parse_args()

    runs = load_runs(args.runs)
    if not runs:
        sys.exit(f"No summary.json found under {args.runs}")
    analyze(runs, args.out_dir)


if __name__ == "__main__":
    main()
