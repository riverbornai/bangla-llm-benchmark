# Results data and charts

The published results: the CSVs every table in the main README is built
from, and the charts drawn from them. Nothing here calls a model API; the
CSVs come from scoring the runs, and the charts come from the CSVs.

For the results themselves (tables, charts, key findings), see the
[main README](../README.md#results). For how the CSVs are produced, see
[`../src/mcq/README.md`](../src/mcq/README.md) and
[`../src/tool/README.md`](../src/tool/README.md). For the runs they are
built from, see [`../src/README.md`](../src/README.md).

```
 runs/<run_id>/mcq/.../summary.json   ──►  src/mcq/report.py   ──►  data/mcq_report.csv, data/mcq_category_accuracy.csv
 runs/<run_id>/tool/.../results.jsonl ──►  src/tool/report.py  ──►  data/tool_report.csv
                                                                          │
                                                                          ▼
                                            src/generate_charts.py  ──►  plots/*.png
```

## Files

| File | What&nbsp;it's&nbsp;for |
|---|---|
| [`data/mcq_report.csv`](data/mcq_report.csv) | MCQ: one row per configuration: questions, API errors, coverage, accuracy (all questions and answered only), latency p50 / p90 / p95, input and output tokens, cost. Written by `src/mcq/report.py`. |
| [`data/mcq_category_accuracy.csv`](data/mcq_category_accuracy.csv) | MCQ: accuracy per configuration in each of the 6 categories. |
| [`data/tool_report.csv`](data/tool_report.csv) | Tool call: one column per model; rows for each category, the judged and strict totals, and every reliability, latency, token and cost metric. |
| [`plots/mcq_accuracy_bar.png`](plots/mcq_accuracy_bar.png), [`plots/tool_accuracy_bar.png`](plots/tool_accuracy_bar.png) | Accuracy per model, sorted high to low. |
| [`plots/mcq_accuracy_latency_bubble.png`](plots/mcq_accuracy_latency_bubble.png), [`plots/tool_accuracy_latency_bubble.png`](plots/tool_accuracy_latency_bubble.png) | Accuracy against p95 latency (log scale); bubble area = cost per run. |
| [`plots/mcq_cost_accuracy.png`](plots/mcq_cost_accuracy.png), [`plots/tool_cost_accuracy.png`](plots/tool_cost_accuracy.png) | Accuracy against cost per run (log scale), with the Pareto frontier; a dashed ring marks a configuration beaten by a cheaper one. |
| [`plots/mcq_category_heatmap.png`](plots/mcq_category_heatmap.png) | MCQ accuracy per configuration and category, rows sorted by mean accuracy. |

## Columns

`mcq_report.csv`:

| Column | Meaning |
|---|---|
| `config_id` | `<model>-thinking-<default-on\|off>[-effort-<level>]`, from `config/config.jsonl` |
| `questions`, `api_errors`, `coverage` | Questions asked, failed API calls, and the share that returned an answer |
| `accuracy_all_questions` | Correct ÷ all questions; an API error counts as wrong. The headline accuracy. |
| `accuracy_answered_only` | Correct ÷ questions that returned an answer |
| `latency_p50_ms`, `latency_p90_s`, `latency_p95_s` | Request latency percentiles (note the mixed units) |
| `input_tokens`, `output_tokens`, `cost_usd` | Tokens for the whole run, and their cost at `PRICING` list prices |

`tool_report.csv` has `section`, `label` and `n`, then one column per model
(`tool__<provider>__<model>`). Cells read `correct/total (accuracy)`; the
`total` row also carries the 95% confidence interval.

## Regenerate

From the repo root:

```bash
# CSVs (point --runs at a local copy of the bucket's runs/ folder)
python src/mcq/report.py --runs <runs-dir> --out-dir results/data
python src/tool/report.py --runs <runs-dir> --out-dir results/data

# charts
python src/generate_charts.py --results results/data --out-dir results/plots \
  --titles "mcq=MCQ benchmark,tool=Tool call benchmark"
```

`generate_charts.py` detects each CSV's layout by its columns, names the
charts after the CSV's prefix (`mcq_`, `tool_`), and gives each provider the
same colour in every chart (Anthropic orange, Google blue, OpenAI green, xAI
grey, Zhipu AI purple). Its accuracy axes are truncated (MCQ 60–90%, tool call
90–100%), so bar heights exaggerate differences; read the confidence
intervals in the main README's tables.

The main README is regenerated from these files with the `benchmark-readme`
skill in Claude Code ("generate the README with the benchmark-readme skill").

> [!NOTE]
> `.gitignore` has a `data/` rule that also matches `results/data/`, so these
> CSVs are not tracked by git and their links break on GitHub until that is
> changed.
