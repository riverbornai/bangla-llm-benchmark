#!/usr/bin/env python3
"""Generate benchmark charts (PNG) from the result CSVs.

Per benchmark: <name>_accuracy_bar.png, <name>_accuracy_latency_bubble.png and
  <name>_cost_accuracy.png (cost vs accuracy scatter with Pareto frontier)
Per category file (config_id + one accuracy column per category, e.g. mcq_category_accuracy.csv):
  <name>_category_heatmap.png  (models x categories, same style as the CER-by-domain heatmap)

Usage:
  python src/generate_charts.py --results results/ --out-dir results/plots --titles "mcq=MCQ benchmark,tool=Tool call benchmark"

Required CSV columns:
  config_id, accuracy_all_questions (or accuracy_answered_only), coverage,
  latency_p50_ms, latency_p95_s, cost_usd
Optional: api_errors, questions

config_id format:  <model>-thinking-<default-on|off>[-effort-<low|medium|high>]
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

HEATMAP_CMAP = "YlOrBr"  # same palette as the CER-by-domain heatmap
HEATMAP_BG = "#FDFDFB"  # off-white figure background

# ----------------------------------------------------------------------------
# Config (edit freely)
# ----------------------------------------------------------------------------
PROVIDERS = {  # first token of the model name -> (display name, color)
    "gemini": ("Google", "#4285F4"),
    "claude": ("Anthropic", "#D97757"),
    "gpt": ("OpenAI", "#10A37F"),
    "grok": ("xAI", "#6B7280"),
    "glm": ("Zhipu AI", "#8E44AD"),
    # provider names as they appear in report.csv columns (tool__<provider>__<model>)
    "google": ("Google", "#4285F4"),
    "anthropic": ("Anthropic", "#D97757"),
    "openai": ("OpenAI", "#10A37F"),
    "xai": ("xAI", "#6B7280"),
    "zai": ("Zhipu AI", "#8E44AD"),
}
FALLBACK_COLORS = ["#E69F00", "#56B4E9", "#CC79A7", "#009E73", "#F0E442"]
LOW_COVERAGE = 0.95  # below this, bars/bubbles are hatched and flagged
ACC_STEPS = {"mcq": 5, "tool": 2}  # accuracy axis tick step per benchmark name
ACC_STEP_DEFAULT = 5
ACC_RANGES = {
    "mcq": (60, 90),
    "tool": (85, 100),
}  # accuracy axis range per benchmark name
ACC_DEFAULT = (50, 100)


def acc_range(name: str) -> tuple[int, int]:
    return ACC_RANGES.get(name, ACC_DEFAULT)


def acc_ticks(name: str) -> range:
    """Accuracy axis ticks for a benchmark, using its tick step."""
    lo, hi = acc_range(name)
    return range(lo, hi + 1, ACC_STEPS.get(name, ACC_STEP_DEFAULT))


def off_scale(df: pd.DataFrame, name: str) -> str:
    """Footnote text for models whose accuracy is below the axis range."""
    lo, _ = acc_range(name)
    low = df[df["accuracy"] * 100 < lo]
    if low.empty:
        return ""
    names = ", ".join(f"{r.label} ({r.accuracy:.1%})" for r in low.itertuples())
    return f" Not shown (below {lo}% axis start): {names}."


MIN_BUBBLE_PT2 = 45  # smallest bubble area (points^2) so cheap models stay visible
MAX_BUBBLE_PT2 = 2600  # area of the most expensive model

CONFIG_RE = re.compile(
    r"^(?P<model>.+?)-thinking-(?P<think>default-on|off)"
    r"(?:-effort-(?P<effort>[a-z]+))?$"
)


# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------
def parse_config(config_id: str) -> dict:
    m = CONFIG_RE.match(config_id)
    if m:
        model, think, effort = m["model"], m["think"], m["effort"]
    else:  # unknown naming: keep the whole id as the model name
        model, think, effort = config_id, "", None
    token = model.split("-")[0].lower()
    return {
        "provider_key": token,
        "model": model,
        "thinking": "off" if think == "off" else ("on" if think else ""),
        "effort": effort or "",
    }


def short_label(row: pd.Series) -> str:
    parts = [row["model"]]
    if row["thinking"] == "off":
        parts.append("no-think")
    if row["effort"]:
        parts.append(row["effort"])
    return " · ".join(parts)


def load(path: str, accuracy: str, latency: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    acc_col = {"all": "accuracy_all_questions", "answered": "accuracy_answered_only"}[
        accuracy
    ]
    lat_col = {"p95": "latency_p95_s", "p50": "latency_p50_ms"}[latency]
    required = ["config_id", acc_col, lat_col, "cost_usd", "coverage"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        sys.exit(f"{path}: missing required column(s): {', '.join(missing)}")

    df = df.dropna(subset=["config_id"]).copy()
    for col in [acc_col, lat_col, "cost_usd", "coverage"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    bad = df[df[[acc_col, lat_col, "cost_usd"]].isna().any(axis=1)]
    if not bad.empty:
        print(f"WARNING: dropping rows with missing numbers: {list(bad['config_id'])}")
        df = df.drop(bad.index)
    if df["config_id"].duplicated().any():
        sys.exit(
            f"{path}: duplicate config_id values: "
            f"{list(df['config_id'][df['config_id'].duplicated()])}"
        )

    parsed = pd.DataFrame([parse_config(c) for c in df["config_id"]], index=df.index)
    df = pd.concat([df, parsed], axis=1)
    df["accuracy"] = df[acc_col]
    df["latency_s"] = df[lat_col] / 1000.0 if latency == "p50" else df[lat_col]
    df["provider"] = df["provider_key"].map(
        lambda k: PROVIDERS.get(k, (k.title(), None))[0]
    )
    df["label"] = df.apply(short_label, axis=1)

    # colors: known providers fixed, unknown ones get fallbacks
    colors, extra = {}, iter(FALLBACK_COLORS)
    for key in df["provider_key"].unique():
        colors[key] = PROVIDERS[key][1] if key in PROVIDERS else next(extra, "#999999")
    df["color"] = df["provider_key"].map(colors)
    df["low_cov"] = df["coverage"] < LOW_COVERAGE
    return df.reset_index(drop=True)


def _num(text: str, pattern: str) -> float | None:
    m = re.search(pattern, str(text))
    return float(m.group(1)) if m else None


def provider_key_for(provider: str, model: str) -> str:
    """Pick the PROVIDERS key for a report column.

    Columns look like tool__<provider>__<model>, but the provider slot is sometimes a
    placeholder (e.g. 'tool'). Fall back to the model's first token (claude, gpt, ...)
    so tool charts use the same brand colors as the MCQ charts.
    """
    key = provider.lower()
    if key in PROVIDERS:
        return key
    return model.split("-")[0].lower()


def load_report(path: str, accuracy: str) -> pd.DataFrame:
    """Load a report.csv (rows = sections/metrics, columns = tool__<provider>__<model>)."""
    raw = pd.read_csv(path, dtype=str).fillna("")
    cols = [c for c in raw.columns if c.startswith("tool__")]
    if not cols:
        sys.exit(f"{path}: no 'tool__<provider>__<model>' columns found")

    def row(label: str) -> pd.Series:
        hit = raw[raw["label"] == label]
        if hit.empty:
            sys.exit(f"{path}: missing row with label '{label}'")
        return hit.iloc[0]

    total = row("total")
    strict = row("strict total (unjudged count as fail)")
    lat, cost, err = row("Latency p50 / p95"), row("Cost total (USD)"), row("API error")
    n_total = float(total["n"])
    acc_row = total if accuracy == "all" else strict

    recs = []
    for c in cols:
        _, provider, model = c.split("__", 2)
        provider = provider_key_for(provider, model)
        a = _num(acc_row[c], r"\((\d+(?:\.\d+)?)%\)")
        p95 = _num(lat[c], r"/\s*([\d.]+)s")
        usd = _num(cost[c], r"\$([\d.]+)")
        if a is None or p95 is None or usd is None:
            sys.exit(f"{path}: could not parse numbers for column {c}")
        ci = re.search(r"CI\s*([\d.]+)%\D+([\d.]+)%", acc_row[c])
        lo, hi = (float(ci[1]), float(ci[2])) if ci else (None, None)
        recs.append(
            {
                "config_id": c,
                "provider_key": provider,
                "model": model,
                "thinking": "",
                "effort": "",
                "accuracy": a / 100,
                "latency_s": p95,
                "cost_usd": usd,
                "coverage": 1 - float(err[c] or 0) / n_total,
                "ci_lo": lo / 100 if lo is not None else None,
                "ci_hi": hi / 100 if hi is not None else None,
            }
        )
    df = pd.DataFrame(recs)
    df["provider"] = df["provider_key"].map(
        lambda k: PROVIDERS.get(k, (k.title(), None))[0]
    )
    df["label"] = df["model"]
    colors, extra = {}, iter(FALLBACK_COLORS)
    for key in df["provider_key"].unique():
        colors[key] = PROVIDERS[key][1] if key in PROVIDERS else next(extra, "#999999")
    df["color"] = df["provider_key"].map(colors)
    df["low_cov"] = df["coverage"] < LOW_COVERAGE
    return df


# ----------------------------------------------------------------------------
# Shared helpers
# ----------------------------------------------------------------------------
def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    ax.set_axisbelow(True)


def provider_legend(df: pd.DataFrame, extra: list | None = None):
    seen, handles = set(), []
    for _, r in df.sort_values("provider").iterrows():
        if r["provider"] not in seen:
            seen.add(r["provider"])
            handles.append(Patch(facecolor=r["color"], label=r["provider"]))
    return handles + (extra or [])


def save(fig, outdir: Path, stem: str, formats: list[str]):
    outdir.mkdir(parents=True, exist_ok=True)
    for fmt in formats:
        p = outdir / f"{stem}.{fmt}"
        fig.savefig(p, dpi=200, bbox_inches="tight", facecolor="white")
        print(f"wrote {p}")
    plt.close(fig)


def footnote(df: pd.DataFrame, acc_name: str, marker: str = "Hatched") -> str:
    notes = [f"Accuracy = {acc_name}."]
    low = df[df["low_cov"]]
    if not low.empty:
        names = ", ".join(
            f"{r.label} ({r.coverage:.0%} answered)" for r in low.itertuples()
        )
        notes.append(f"{marker} = low coverage (many API errors): {names}.")
    return textwrap.fill(" ".join(notes), 150)


# ----------------------------------------------------------------------------
# Chart 1: accuracy per model (bar)
# ----------------------------------------------------------------------------
def accuracy_bar(df, title, acc_name, outdir, name, formats):
    d = df.sort_values("accuracy", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(max(9, 0.8 * len(d) + 2), 6.6))
    bars = ax.bar(range(len(d)), d["accuracy"] * 100, color=d["color"], width=0.72)
    has_ci = "ci_lo" in d and d["ci_lo"].notna().all()
    if has_ci:
        lo = (d["accuracy"] - d["ci_lo"]) * 100
        hi = (d["ci_hi"] - d["accuracy"]) * 100
        ax.errorbar(
            range(len(d)),
            d["accuracy"] * 100,
            yerr=[lo, hi],
            fmt="none",
            ecolor="#111",
            elinewidth=1.2,
            capsize=4,
            zorder=4,
        )
    for bar, low in zip(bars, d["low_cov"]):
        if low:
            bar.set_hatch("///")
            bar.set_edgecolor("white")
    y_lo, y_hi = acc_range(name)
    span = y_hi - y_lo
    label_y = []
    for i, v in enumerate(d["accuracy"] * 100):
        top = d["ci_hi"].iloc[i] * 100 if has_ci else v
        if v < y_lo:  # off-scale: named in the footnote instead
            continue
        label_y.append(top + 0.025 * span)
        ax.text(i, label_y[-1], f"{v:.1f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(range(len(d)))
    ax.set_xticklabels(d["label"], rotation=40, ha="right", fontsize=9)
    # headroom so value labels above the error bars never reach the title
    ax.set_ylim(y_lo, max([y_hi] + [y + 0.06 * span for y in label_y]))
    ax.set_yticks(acc_ticks(name))
    ax.set_ylabel("Accuracy (%)")
    ax.set_title(
        f"{title}: accuracy per model",
        loc="left",
        fontsize=14,
        fontweight="bold",
        pad=14,
    )
    style_axes(ax)
    ax.legend(
        handles=provider_legend(d),
        frameon=False,
        loc="upper left",
        bbox_to_anchor=(1.01, 1.0),
        title="Provider",
    )
    note = (
        footnote(d, acc_name)
        + (" Error bars = 95% confidence interval." if has_ci else "")
        + off_scale(d, name)
    )
    ax.set_xlabel(note, fontsize=8, color="#555", loc="left", labelpad=12)
    save(fig, outdir, f"{name}_accuracy_bar", formats)


# ----------------------------------------------------------------------------
# Chart 2: accuracy vs latency, bubble area = cost
# ----------------------------------------------------------------------------
def bubble_sizes(cost: pd.Series) -> pd.Series:
    """Area proportional to cost, with a floor so cheap models remain visible."""
    cmax = cost.max()
    return (cost / cmax * MAX_BUBBLE_PT2).clip(lower=MIN_BUBBLE_PT2)


def place_labels(fig, ax, xs, ys, sizes, labels, fontsize=8):
    """Greedy label placement: try 8 spots around each bubble, keep the least overlapping."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    dpi_scale = fig.dpi / 72.0
    pts = ax.transData.transform(list(zip(xs, ys)))
    radii = [math.sqrt(s / math.pi) * dpi_scale for s in sizes]  # px
    axbox = ax.get_window_extent(renderer)

    def overlap(a, b):
        w = min(a.x1, b.x1) - max(a.x0, b.x0)
        h = min(a.y1, b.y1) - max(a.y0, b.y0)
        return max(w, 0) * max(h, 0)

    placed = []
    order = sorted(range(len(xs)), key=lambda i: -sizes[i])  # big bubbles first
    texts = {}
    for i in order:
        r = math.sqrt(sizes[i] / math.pi)  # bubble radius in points
        cands = []
        for k in (1.0, 2.2, 3.4):  # nearer spots first; farther ones get a leader line
            d = r + 3 + (k - 1) * 9
            cands += [
                (d, 0, "left", "center"),
                (-d, 0, "right", "center"),
                (0, d, "center", "bottom"),
                (0, -d, "center", "top"),
                (d * 0.7, d * 0.7, "left", "bottom"),
                (-d * 0.7, d * 0.7, "right", "bottom"),
                (d * 0.7, -d * 0.7, "left", "top"),
                (-d * 0.7, -d * 0.7, "right", "top"),
            ]
        t = ax.annotate(
            labels[i],
            (xs[i], ys[i]),
            xytext=(0, 0),
            textcoords="offset points",
            fontsize=fontsize,
            color="#222",
        )
        best = None
        for dx, dy, ha, va in cands:
            t.xyann = (dx, dy)
            t.set_ha(ha)
            t.set_va(va)
            bb = t.get_window_extent(renderer)
            score = sum(overlap(bb, p) for p in placed) + 40 * (math.hypot(dx, dy) - r)
            for j, (px, py) in enumerate(pts):  # avoid covering bubbles
                box = type(bb)(
                    [[px - radii[j], py - radii[j]], [px + radii[j], py + radii[j]]]
                )
                score += 0.6 * overlap(bb, box)
            if (
                bb.x0 < axbox.x0
                or bb.x1 > axbox.x1
                or bb.y0 < axbox.y0
                or bb.y1 > axbox.y1
            ):
                score += 1e6
            if best is None or score < best[0]:
                best = (score, dx, dy, ha, va)
        _, dx, dy, ha, va = best
        t.xyann = (dx, dy)
        t.set_ha(ha)
        t.set_va(va)
        bb = t.get_window_extent(renderer)
        placed.append(bb)
        texts[i] = t
        cx, cy = pts[i]
        nx, ny = min(max(cx, bb.x0), bb.x1), min(
            max(cy, bb.y0), bb.y1
        )  # nearest bbox point
        dist = math.hypot(nx - cx, ny - cy)
        if (
            dist > radii[i] + 2 * dpi_scale
        ):  # label is not adjacent: draw edge-to-label line
            ex, ey = cx + (nx - cx) / dist * radii[i], cy + (ny - cy) / dist * radii[i]
            (x0, y0), (x1, y1) = ax.transData.inverted().transform([(ex, ey), (nx, ny)])
            ax.plot([x0, x1], [y0, y1], color="#888", lw=0.6, zorder=2)
    return texts


def bubble_chart(df, title, acc_name, lat_name, outdir, name, formats):
    d = df.copy()
    d["size"] = bubble_sizes(d["cost_usd"])
    d = d.sort_values("size", ascending=False).reset_index(
        drop=True
    )  # small ones on top
    fig, ax = plt.subplots(figsize=(11, 7.4))

    ax.scatter(
        d["latency_s"],
        d["accuracy"] * 100,
        s=d["size"],
        c=d["color"],
        alpha=0.72,
        edgecolors=["#111" if low else "white" for low in d["low_cov"]],
        linewidths=[1.6 if low else 0.8 for low in d["low_cov"]],
        zorder=3,
    )
    for r in d[d["low_cov"]].itertuples():  # dashed ring on low-coverage bubbles
        ax.scatter(
            [r.latency_s],
            [r.accuracy * 100],
            s=r.size,
            facecolors="none",
            edgecolors="#111",
            linestyles="--",
            linewidths=1.4,
            zorder=4,
        )

    use_log = d["latency_s"].max() / d["latency_s"].min() > 4
    if use_log:
        ax.set_xscale("log")
        ticks = [
            t
            for t in (1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300)
            if d["latency_s"].min() / 1.6 <= t <= d["latency_s"].max() * 1.7
        ]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{t:g}" for t in ticks])
        ax.minorticks_off()
    ax.set_xlabel(f"{lat_name} (seconds{', log scale' if use_log else ''})  → slower")
    ax.set_ylabel("Accuracy (%)  ↑ better")
    ax.set_title(
        f"{title}: accuracy vs latency (bubble size = cost per run)",
        loc="left",
        fontsize=14,
        fontweight="bold",
    )
    ax.grid(color="#E5E7EB", linewidth=0.8, which="both")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # headroom so bubbles/labels don't clip
    xmin, xmax = d["latency_s"].min(), d["latency_s"].max()
    if use_log:
        ax.set_xlim(xmin / 1.5, xmax * 1.6)
    else:
        span = xmax - xmin
        ax.set_xlim(xmin - 0.35 * span, xmax + 0.45 * span)
    ax.set_ylim(*acc_range(name))
    ax.set_yticks(acc_ticks(name))

    place_labels(
        fig,
        ax,
        d["latency_s"].tolist(),
        (d["accuracy"] * 100).tolist(),
        d["size"].tolist(),
        d["label"].tolist(),
    )

    # size legend: reference costs drawn with the same size scale
    cmax = d["cost_usd"].max()
    floor_cost = MIN_BUBBLE_PT2 / MAX_BUBBLE_PT2 * cmax
    nice = [m * 10**e for e in range(-2, 4) for m in (1, 2, 3, 5)]
    lo = max(
        floor_cost, d["cost_usd"].min() * 0.5
    )  # only sizes in the range of the data
    pool = [v for v in nice if lo <= v <= cmax * 0.95] or [cmax / 2]
    if len(pool) > 4:  # keep 4 roughly evenly spaced reference sizes
        pool = [pool[round(k * (len(pool) - 1) / 3)] for k in range(4)]
    refs = pool
    size_handles = [
        Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            color="#9CA3AF",
            alpha=0.8,
            markersize=math.sqrt(max(v / cmax * MAX_BUBBLE_PT2, MIN_BUBBLE_PT2)),
            label=f"${v:g}",
        )
        for v in refs
    ]
    leg1 = ax.legend(
        handles=provider_legend(d),
        frameon=False,
        loc="lower left",
        title="Provider",
        fontsize=9,
        title_fontsize=9,
    )
    ax.add_artist(leg1)
    ax.legend(
        handles=size_handles,
        frameon=False,
        loc="lower right",
        title="Cost per run",
        fontsize=9,
        title_fontsize=9,
        labelspacing=2.6,
        borderpad=1.8,
        handletextpad=1.6,
        labelcolor="#222",
    )

    clipped = (d["cost_usd"] / cmax * MAX_BUBBLE_PT2 < MIN_BUBBLE_PT2).any()
    note = (
        footnote(d, acc_name, "Dashed ring")
        + " Bubble area is proportional to cost"
        + (
            f" (smallest bubbles are enlarged to stay visible; min cost ${d['cost_usd'].min():.2f})."
            if clipped
            else "."
        )
        + off_scale(d, name)
    )
    fig.text(0.01, 0.0, note, fontsize=8, color="#555", va="top", wrap=True)
    save(fig, outdir, f"{name}_accuracy_latency_bubble", formats)


# ----------------------------------------------------------------------------
# Chart 3: cost vs accuracy with Pareto frontier (scatter)
# ----------------------------------------------------------------------------
def pareto_frontier(d: pd.DataFrame) -> pd.DataFrame:
    """Models no other model beats on both axes: nothing cheaper is at least as accurate.

    Walks models from cheapest to most expensive, keeping each new accuracy maximum.
    """
    best = -math.inf
    keep = []
    for r in d.sort_values(
        ["cost_usd", "accuracy"], ascending=[True, False]
    ).itertuples():
        if r.accuracy > best:
            keep.append(r.config_id)
            best = r.accuracy
    return d[d["config_id"].isin(keep)].sort_values("cost_usd")


def cost_accuracy_chart(df, title, acc_name, outdir, name, formats):
    d = df.copy()
    d["size"] = 200.0  # uniform marker area, also used by the label placer
    front = pareto_frontier(d)
    on_front = d["config_id"].isin(set(front["config_id"]))
    fig, ax = plt.subplots(figsize=(11, 7.4))

    ax.plot(
        front["cost_usd"],
        front["accuracy"] * 100,
        color="#6B7280",
        lw=1.4,
        zorder=2,
        solid_capstyle="round",
    )
    ax.scatter(
        d["cost_usd"],
        d["accuracy"] * 100,
        s=d["size"],
        c=d["color"],
        alpha=0.85,
        edgecolors=["#111" if f else "white" for f in on_front],
        linewidths=[1.6 if f else 0.8 for f in on_front],
        zorder=3,
    )
    for r in d[~on_front].itertuples():  # dashed ring on dominated models
        ax.scatter(
            [r.cost_usd],
            [r.accuracy * 100],
            s=r.size,
            facecolors="none",
            edgecolors="#111",
            linestyles="--",
            linewidths=1.4,
            zorder=4,
        )

    use_log = d["cost_usd"].min() > 0 and d["cost_usd"].max() / d["cost_usd"].min() > 10
    if use_log:
        ax.set_xscale("log")
        ticks = [
            t
            for t in (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200)
            if d["cost_usd"].min() / 1.6 <= t <= d["cost_usd"].max() * 1.7
        ]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"${t:g}" for t in ticks])
        ax.minorticks_off()
    ax.set_xlabel(
        f"Cost per run (USD{', log scale' if use_log else ''})  → more expensive"
    )
    ax.set_ylabel("Accuracy (%)  ↑ better")
    ax.set_title(
        f"{title}: accuracy vs cost with Pareto frontier",
        loc="left",
        fontsize=14,
        fontweight="bold",
    )
    ax.grid(color="#E5E7EB", linewidth=0.8, which="both")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # headroom so points/labels don't clip
    xmin, xmax = d["cost_usd"].min(), d["cost_usd"].max()
    if use_log:
        ax.set_xlim(xmin / 1.5, xmax * 1.6)
    else:
        span = max(xmax - xmin, 1e-9)
        ax.set_xlim(max(xmin - 0.35 * span, 0), xmax + 0.45 * span)
    ax.set_ylim(*acc_range(name))
    ax.set_yticks(acc_ticks(name))

    place_labels(
        fig,
        ax,
        d["cost_usd"].tolist(),
        (d["accuracy"] * 100).tolist(),
        d["size"].tolist(),
        d["label"].tolist(),
    )

    ax.legend(
        handles=provider_legend(d),
        frameon=False,
        loc="lower right",
        title="Provider",
        fontsize=9,
        title_fontsize=9,
    )

    note = (
        footnote(d, acc_name)
        + " Line = Pareto frontier (no model is both cheaper and more accurate)."
        + (
            " Dashed ring = dominated model (a cheaper model is at least as accurate)."
            if (~on_front).any()
            else ""
        )
        + off_scale(d, name)
    )
    fig.text(0.01, 0.0, note, fontsize=8, color="#555", va="top", wrap=True)
    save(fig, outdir, f"{name}_cost_accuracy", formats)


# ----------------------------------------------------------------------------
# Chart 4: accuracy by category (heatmap, models x categories)
# ----------------------------------------------------------------------------
def load_category(path: str) -> pd.DataFrame:
    """Load a category-accuracy CSV: config_id + one accuracy column (0-1) per category."""
    df = pd.read_csv(path).dropna(subset=["config_id"]).copy()
    cats = [c for c in df.columns if c != "config_id"]
    for c in cats:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if df["config_id"].duplicated().any():
        sys.exit(f"{path}: duplicate config_id values")
    parsed = pd.DataFrame([parse_config(c) for c in df["config_id"]], index=df.index)
    df["label"] = parsed.apply(short_label, axis=1)
    df["mean"] = df[cats].mean(axis=1)
    return df.sort_values("mean", ascending=False).reset_index(drop=True)


def category_heatmap(
    df: pd.DataFrame, title: str, outdir: Path, name: str, formats: list[str]
) -> None:
    """Models (rows, best first) x categories (columns); cell = accuracy %, darker = higher."""
    cats = [c for c in df.columns if c not in ("config_id", "label", "mean")]
    vals = df[cats].to_numpy(dtype=float) * 100
    vmin = math.floor(float(pd.DataFrame(vals).min().min()) / 5) * 5
    vmax = math.ceil(float(pd.DataFrame(vals).max().max()) / 5) * 5
    fig, ax = plt.subplots(
        figsize=(max(9.0, 1.15 * len(cats) + 4.5), max(4.0, 0.62 * len(df) + 2.2))
    )
    fig.patch.set_facecolor(HEATMAP_BG)
    ax.set_facecolor(HEATMAP_BG)
    im = ax.imshow(vals, cmap=HEATMAP_CMAP, aspect="auto", vmin=vmin, vmax=vmax)
    cmap = plt.get_cmap(HEATMAP_CMAP)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            v = vals[i, j]
            if math.isnan(v):
                ax.text(j, i, "—", ha="center", va="center", fontsize=9, color="#555")
                continue
            r, g, b, _ = cmap((v - vmin) / (vmax - vmin))
            dark = 0.299 * r + 0.587 * g + 0.114 * b < 0.6  # white text on dark cells
            ax.text(
                j,
                i,
                f"{v:.1f}",
                ha="center",
                va="center",
                fontsize=9,
                color="white" if dark else "#111",
            )
    ax.set_xticks(range(len(cats)))
    ax.set_xticklabels(cats, rotation=35, ha="right", fontsize=10, color="#444")
    ax.set_yticks(range(len(df)))
    ax.set_yticklabels(df["label"], fontsize=10, color="#444")
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title(f"{title}: accuracy (%) by category", loc="left", fontsize=14, pad=14)
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.03)
    cbar.set_label("Accuracy % (higher is better)", color="#444")
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(length=0, labelsize=9, colors="#444")
    outdir.mkdir(parents=True, exist_ok=True)
    for fmt in formats:
        p = outdir / f"{name}_category_heatmap.{fmt}"
        fig.savefig(p, dpi=200, bbox_inches="tight", facecolor=HEATMAP_BG)
        print(f"wrote {p}")
    plt.close(fig)


# ----------------------------------------------------------------------------
def detect_kind(path: Path) -> str | None:
    """'overall' (one row per config_id), 'report' (tool__<provider>__<model> columns),
    'category' (config_id + one accuracy column per category) or None."""
    try:
        cols = list(pd.read_csv(path, nrows=0).columns)
    except Exception:
        return None
    if any(c.startswith("tool__") for c in cols) and "label" in cols:
        return "report"
    if {"config_id", "cost_usd"} <= set(cols) and (
        "accuracy_all_questions" in cols or "accuracy_answered_only" in cols
    ):
        return "overall"
    if (
        cols[:1] == ["config_id"]
        and len(cols) > 2
        and not any(
            c.startswith(("accuracy", "latency")) or c in ("cost_usd", "coverage")
            for c in cols
        )
    ):
        return "category"
    return None


STRIP = re.compile(
    r"[_\-. ]*(category[_\-. ]*accuracy|category|overall|report|results?|summary)[_\-. ]*$",
    re.I,
)


def benchmark_name(path: Path) -> str:
    """mcq_overall.csv -> mcq ; tool-report.csv -> tool ; overall.csv in mcq-run/ -> mcq-run"""
    stem = path.stem
    name = STRIP.sub("", stem).strip("_-. ")
    if not name:  # plain overall.csv / report.csv: use the folder name
        name = path.parent.name or stem
    return name


def default_title(name: str) -> str:
    words = re.sub(r"[_\-]+", " ", name).strip()
    words = words.upper() if len(words) <= 3 else words.capitalize()
    return f"{words} benchmark"


def render(df, name, title, outdir, accuracy, latency, is_report, formats):
    if is_report:
        acc_name = (
            "accuracy, 'total' row of report"
            if accuracy == "all"
            else "strict accuracy (unjudged count as fail)"
        )
    else:
        acc_name = (
            "accuracy over all questions"
            if accuracy == "all"
            else "accuracy on answered questions only"
        )
    lat_name = "p95 latency" if latency == "p95" else "p50 latency"
    accuracy_bar(df, title, acc_name, outdir, name, formats)
    bubble_chart(df, title, acc_name, lat_name, outdir, name, formats)
    cost_accuracy_chart(df, title, acc_name, outdir, name, formats)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument(
        "--results",
        help="folder with all result CSVs; each file's layout is detected "
        "automatically (overall / report; category files are skipped)",
    )
    ap.add_argument("--overall", help="single overall.csv (one row per config_id)")
    ap.add_argument(
        "--report", help="single report.csv (one column per tool__<provider>__<model>)"
    )
    ap.add_argument(
        "--category", help="single category-accuracy CSV -> <name>_category_heatmap.png"
    )
    ap.add_argument(
        "--name", help="file prefix for --overall/--report, e.g. mcq or tool"
    )
    ap.add_argument(
        "--title", help='chart title for --overall/--report, e.g. "MCQ benchmark"'
    )
    ap.add_argument(
        "--titles",
        default="",
        help="with --results: name=title pairs, e.g. "
        '"mcq=MCQ benchmark,tool=Tool call benchmark"',
    )
    ap.add_argument("--out-dir", default="results/plots")
    ap.add_argument(
        "--accuracy",
        choices=["all", "answered"],
        default="all",
        help="overall.csv: all = accuracy_all_questions (default), answered = "
        "accuracy_answered_only.\nreport.csv: all = 'total' row (default), "
        "answered = 'strict total (unjudged count as fail)' row.",
    )
    ap.add_argument("--latency", choices=["p95", "p50"], default="p95")
    a = ap.parse_args()

    outdir = Path(a.out_dir)
    formats = ["png"]

    if a.results:
        root = Path(a.results)
        if not root.is_dir():
            ap.error(f"--results: {root} is not a folder")
        titles = dict(t.split("=", 1) for t in a.titles.split(",") if "=" in t)
        jobs, seen = [], {}
        for f in sorted(root.rglob("*.csv")):
            if outdir.resolve() in f.resolve().parents:
                continue
            kind = detect_kind(f)
            if kind is None:
                print(f"skip {f} (not an overall or report layout)")
                continue
            name = benchmark_name(f)
            if (name, kind) in seen:
                sys.exit(
                    f"{f} and {seen[(name, kind)]} would both be named '{name}'. "
                    f"Rename them (e.g. mcq_overall.csv, tool_report.csv)."
                )
            seen[(name, kind)] = f
            jobs.append((f, kind, name))
        if not jobs:
            sys.exit(f"no overall/report CSV files found under {root}")
        for f, kind, name in jobs:
            if kind == "category":
                print(f"{f} -> category, name '{name}'")
                category_heatmap(
                    load_category(str(f)),
                    titles.get(name, default_title(name)),
                    outdir,
                    name,
                    formats,
                )
                continue
            if kind == "report" and a.latency != "p95":
                print(
                    f"note: {f.name}: --latency p50 only applies to overall files, using p95"
                )
            print(f"{f} -> {kind}, name '{name}'")
            lat = "p95" if kind == "report" else a.latency
            df = (
                load_report(str(f), a.accuracy)
                if kind == "report"
                else load(str(f), a.accuracy, lat)
            )
            render(
                df,
                name,
                titles.get(name, default_title(name)),
                outdir,
                a.accuracy,
                lat,
                kind == "report",
                formats,
            )
        return

    if a.category:
        if not (a.name and a.title):
            ap.error("--name and --title are required with --category")
        category_heatmap(load_category(a.category), a.title, outdir, a.name, formats)
        return
    if bool(a.overall) == bool(a.report):
        ap.error("give --results <folder>, or exactly one of --overall / --report")
    if not (a.name and a.title):
        ap.error("--name and --title are required with --overall / --report")
    if a.report:
        if a.latency != "p95":
            ap.error("--latency p50 is only supported with --overall")
        df = load_report(a.report, a.accuracy)
    else:
        df = load(a.overall, a.accuracy, a.latency)
    render(df, a.name, a.title, outdir, a.accuracy, a.latency, bool(a.report), formats)


if __name__ == "__main__":
    main()
