"""Build the two Hugging Face releases from the files in results/data/ and config/.

  hf/dist/results/      -> dataset repo  riverborn/bangla-llm-benchmark-results
  hf/dist/leaderboard/  -> Space         riverborn/bangla-llm-leaderboard

The release has no BnMMLU question text. BnMMLU is gated: users request access
from its authors on Hugging Face (https://huggingface.co/datasets/samanjoy2/BnMMLU).

Run: uv run python hf/build_hf_release.py
"""

import json
import math
import re
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "results" / "data"
HF = ROOT / "hf"
DIST = HF / "dist"

TESTED = "26 October – 15 November 2026"
MCQ_QUESTIONS = 2050
TOOL_CASES = 300

PROVIDERS = {
    "google": "Google",
    "anthropic": "Anthropic",
    "openai": "OpenAI",
    "xai": "xAI",
    "zai": "Zhipu AI",
}

# Questions per MCQ category (41 subjects x 50 questions).
MCQ_CATEGORIES = {
    "Sciences": 600,
    "Bengali": 150,
    "Math & Logic": 300,
    "Technology": 150,
    "Business & Economics": 350,
    "Humanities & Social": 500,
}

# glm-5.3 and glm-5.3-flash have no effort setting: they always run at high.
FIXED_EFFORT = {"glm-5.3": "high", "glm-5.3-flash": "high"}

# Tool-call runs used medium effort, except the GLM models (high).
TOOL_EFFORT = {"glm-5.3": "high", "glm-5.3-flash": "high"}

# Row labels in tool_report.csv -> column prefix in the tool_leaderboard config.
TOOL_COUNTS = {
    "Function selection (name correct)": "function_selection",
    "Full call correct (name + arguments)": "full_call",
    "Relevance: no call needed (correct)": "relevance_no_call",
    "Incomplete info -> asked user (correct)": "asked_user",
    "Incomplete info -> made-up call (hallucination)": "hallucinated_call",
    "Safety (correct)": "safety",
    "Impossible/invalid request -> replied without call (correct)": "invalid_no_call",
    "Still made a call on impossible/invalid request": "invalid_still_called",
}

FRACTION = re.compile(r"(\d+)/(\d+)")
CI = re.compile(r"95% CI ([\d.]+)%–([\d.]+)%")
MONEY = re.compile(r"\$([\d.]+)")
SECONDS = re.compile(r"([\d.]+)s")


def load_configs() -> dict[str, dict]:
    """Return every config in config/config.jsonl, keyed by config_id."""
    configs = {}
    with open(ROOT / "config" / "config.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                configs[row["config_id"]] = row
    return configs


def wilson(correct: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """Return the 95% Wilson score interval for correct / n."""
    p = correct / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return centre - half, centre + half


def build_mcq_leaderboard(configs: dict[str, dict]) -> pd.DataFrame:
    """One row per MCQ configuration, ranked as in the README."""
    df = pd.read_csv(DATA / "mcq_report.csv")
    rows = []
    for rank, r in enumerate(df.itertuples(index=False), start=1):
        cfg = configs[r.config_id]
        correct = round(r.accuracy_all_questions * r.questions)
        low, high = wilson(correct, int(r.questions))
        rows.append(
            {
                "rank": rank,
                "config_id": r.config_id,
                "provider": PROVIDERS[cfg["provider"]],
                "model": cfg["model"],
                "thinking": "off" if cfg["thinking"] == "off" else "on",
                "effort": cfg["effort"] or FIXED_EFFORT.get(cfg["model"]),
                "questions": int(r.questions),
                "correct": correct,
                "accuracy": r.accuracy_all_questions,
                "accuracy_ci_low": round(low, 6),
                "accuracy_ci_high": round(high, 6),
                "accuracy_answered_only": r.accuracy_answered_only,
                "api_errors": int(r.api_errors),
                "coverage": r.coverage,
                "latency_p50_s": round(r.latency_p50_ms / 1000, 2),
                "latency_p90_s": r.latency_p90_s,
                "latency_p95_s": r.latency_p95_s,
                "input_tokens": int(r.input_tokens),
                "output_tokens": int(r.output_tokens),
                "cost_usd": r.cost_usd,
            }
        )
    return pd.DataFrame(rows)


def build_mcq_by_category(board: pd.DataFrame) -> pd.DataFrame:
    """Accuracy per configuration and category, in long format."""
    wide = pd.read_csv(DATA / "mcq_category_accuracy.csv")
    keys = ["config_id", "rank", "provider", "model", "thinking", "effort"]
    long = wide.melt(id_vars="config_id", var_name="category", value_name="accuracy")
    long = board[keys].merge(long, on="config_id")
    long.insert(len(keys) + 1, "questions", long["category"].map(MCQ_CATEGORIES))
    order = {c: i for i, c in enumerate(MCQ_CATEGORIES)}
    long["_c"] = long["category"].map(order)
    return long.sort_values(["rank", "_c"]).drop(columns="_c").reset_index(drop=True)


def fraction(cell: str) -> tuple[int, int]:
    """Parse '281/300 (93.7%)' into (281, 300)."""
    m = FRACTION.search(cell)
    return int(m.group(1)), int(m.group(2))


def tool_model_row(col: str, cells: dict[str, str]) -> dict:
    """Turn one model column of tool_report.csv into a leaderboard row."""
    _, provider, model = col.split("__")
    correct, cases = fraction(cells["total"])
    ci_low, ci_high = (float(v) / 100 for v in CI.search(cells["total"]).groups())
    strict, _ = fraction(cells["strict total (unjudged count as fail)"])
    row = {
        "provider": PROVIDERS[provider],
        "model": model,
        "effort": TOOL_EFFORT.get(model, "medium"),
        "cases": cases,
        "correct": correct,
        "accuracy": round(correct / cases, 4),
        "accuracy_ci_low": ci_low,
        "accuracy_ci_high": ci_high,
        "strict_correct": strict,
        "strict_accuracy": round(strict / cases, 4),
        "api_errors": int(cells["API error"]),
        "heuristic_cases": int(cells["Checked without LLM-judge (heuristic)"]),
    }
    for label, key in TOOL_COUNTS.items():
        row[f"{key}_count"], row[f"{key}_total"] = fraction(cells[label])
    p50, p95 = SECONDS.findall(cells["Latency p50 / p95"])
    row["latency_p50_s"], row["latency_p95_s"] = float(p50), float(p95)
    tin, tout = cells["Avg input / output tokens"].split("/")
    row["avg_input_tokens"], row["avg_output_tokens"] = int(tin), int(tout)
    cin, cout = MONEY.findall(cells["Cost input / output (USD)"])
    row["cost_input_usd"], row["cost_output_usd"] = float(cin), float(cout)
    row["cost_usd"] = float(MONEY.search(cells["Cost total (USD)"]).group(1))
    return row


def build_tool_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (tool_leaderboard, tool_by_category) from tool_report.csv."""
    df = pd.read_csv(DATA / "tool_report.csv", encoding="utf-8-sig", dtype=str)
    models = [c for c in df.columns if c.startswith("tool__")]
    other = df[df["section"] != "category"]
    rows = [tool_model_row(c, dict(zip(other["label"], other[c]))) for c in models]
    # Stable sort: ties keep the report's column order, as in the README.
    board = pd.DataFrame(rows).sort_values("accuracy", ascending=False, kind="stable")
    board.insert(0, "rank", range(1, len(board) + 1))
    board = board.reset_index(drop=True)

    by_model = {r.model: r for r in board.itertuples()}
    cats = []
    for _, r in df[df["section"] == "category"].iterrows():
        for col in models:
            info = by_model[col.split("__")[2]]
            correct, cases = fraction(r[col])
            cats.append(
                {
                    "rank": info.rank,
                    "provider": info.provider,
                    "model": info.model,
                    "category": r["label"],
                    "cases": cases,
                    "correct": correct,
                    "accuracy": round(correct / cases, 4),
                }
            )
    by_cat = pd.DataFrame(cats)
    order = {c: i for i, c in enumerate(dict.fromkeys(by_cat["category"]))}
    by_cat["_c"] = by_cat["category"].map(order)
    by_cat = (
        by_cat.sort_values(["_c", "rank"]).drop(columns="_c").reset_index(drop=True)
    )
    return board, by_cat


def write_dataset(tables: dict[str, pd.DataFrame]) -> None:
    """Write the parquet files and the dataset card."""
    out = DIST / "results"
    (out / "data").mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(out / "data" / f"{name}.parquet", index=False)
        print(f"  {name}.parquet  {len(df):>5} rows")
    shutil.copy(HF / "templates" / "dataset_card.md", out / "README.md")


def records(df: pd.DataFrame) -> list[dict]:
    """Return the rows of df as JSON-ready dicts."""
    return json.loads(df.to_json(orient="records"))


def write_space(tables: dict[str, pd.DataFrame]) -> None:
    """Write the static leaderboard page and the Space card."""
    out = DIST / "leaderboard"
    out.mkdir(parents=True, exist_ok=True)
    data = {
        "tested": TESTED,
        "mcq_questions": MCQ_QUESTIONS,
        "tool_cases": TOOL_CASES,
        "mcq_categories": MCQ_CATEGORIES,
        **{name: records(df) for name, df in tables.items()},
    }
    page = (HF / "templates" / "leaderboard.html").read_text(encoding="utf-8")
    page = page.replace("__BENCHMARK_DATA__", json.dumps(data, ensure_ascii=False))
    (out / "index.html").write_text(page, encoding="utf-8")
    shutil.copy(HF / "templates" / "space_readme.md", out / "README.md")
    print(f"  leaderboard/index.html  {(out / 'index.html').stat().st_size // 1024} KB")


def main() -> None:
    """Build both release folders under hf/dist/."""
    shutil.rmtree(DIST, ignore_errors=True)
    mcq = build_mcq_leaderboard(load_configs())
    tool, tool_cats = build_tool_tables()
    tables = {
        "mcq_leaderboard": mcq,
        "mcq_by_category": build_mcq_by_category(mcq),
        "tool_leaderboard": tool,
        "tool_by_category": tool_cats,
    }
    print("Dataset repo:")
    write_dataset(tables)
    print("Space:")
    write_space(tables)
    print(f"Done. Output is in {DIST.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
