# Runner

The benchmark runners: one script per provider and benchmark type. Each one
reads a configuration from [`../config/config.jsonl`](../config/config.jsonl),
sends one request per item to the provider's API, and writes the raw replies,
a `run_config.json` and a `summary.json` to the output folder. The published runs used
these same scripts, run as a Google Cloud Run job; they run the same way on
any machine.

For the benchmark's results, see the [main README](../README.md#results).
For what each benchmark asks and how it is scored, see
[`mcq/README.md`](mcq/README.md) and [`tool/README.md`](tool/README.md).
For the CSVs and charts built from the runs, see
[`../results/README.md`](../results/README.md).

```
 config/config.jsonl (one config_id per model, thinking mode and effort)
        │
        ▼
 python src/<mcq|tool>/providers/<provider>.py --config-id X  ──► provider API
        │
        ▼
 runs/<run_id>/<mcq|tool>/<provider>/<model>/
        results.jsonl   +   run_config.json   +   summary.json
        │
        ▼
 src/mcq/report.py, src/tool/report.py  ──►  results/data/*.csv  ──►  results/plots/*.png
```

Running and scoring are separate steps. Runners never score, and scoring
never calls a model API (except the optional LLM judge for tool calls).

## Files

| File | What&nbsp;it's&nbsp;for |
|---|---|
| [`providers_core.py`](providers_core.py) | Shared by every runner: config loading, run folders, latency stats, safe error text, `PRICING` (USD per 1M input / output tokens) and the GCS FUSE-safe `ResultsFile`. |
| [`mcq/providers/`](mcq/providers/) | MCQ runners: `claude.py`, `gemini.py`, `gpt.py`, `grok.py`, `glm.py`, plus `common.py` (CLI, prompt, run loop) and `openai_compat.py`. |
| [`tool/providers/`](tool/providers/) | Tool-call runners with the same names, plus `tool_common.py` (CLI, run loop) and `tool_responses.py`. |
| [`mcq/report.py`](mcq/report.py), [`tool/report.py`](tool/report.py) | Turn runs into the CSVs in `results/data/`. See the benchmark READMEs. |
| [`generate_charts.py`](generate_charts.py) | Draws the charts in `results/plots/` from those CSVs. |

## Setup

```bash
uv sync
cp .env.sample .env    # then fill in the keys you need
```

`.env` is gitignored, never commit it. It holds `ANTHROPIC_API_KEY`,
`GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `OPENAI_API_KEY`, `XAI_API_KEY`,
`ZAI_API_KEY`, and `HF_TOKEN` for downloading BnMMLU.

The MCQ runners read `data/bnmmlu_test_set.csv`. Build it with
`uv run python scripts/build_test_set.py` after your BnMMLU access request is
approved on [Hugging Face](https://huggingface.co/datasets/samanjoy2/BnMMLU).
The file is gitignored: the questions must not be redistributed.

### Configuration

| File | What&nbsp;it&nbsp;holds |
|---|---|
| [`../config/config.jsonl`](../config/config.jsonl) | One JSON object per `config_id`: provider, model, thinking, effort, `max_tokens`, temperature. The only place run settings live. |
| [`../config/target_models.json`](../config/target_models.json) | The models in scope, per provider. |
| [`../config/providers.yaml`](../config/providers.yaml) | Per provider: runner modules, SDK, API key names, and how its thinking and effort flags work, with doc links. |

A `config_id` reads as `<model>-thinking-<default-on|off>[-effort-<level>]`.
If a provider does not support a flag, it is not sent and is recorded as
`null` in `run_config.json`. A config with `"temperature": null` never sends
temperature; otherwise it is `0`.

## Computation

Each run writes to `runs/<run_id>/<mcq|tool>/<provider>/<model>/`:

| File | Contents |
|---|---|
| `results.jsonl` | One line per item (fields below). Rewritten every 200 items and at the end, so it also works on a mounted bucket (GCS FUSE does not support appends). |
| `run_config.json` | The full config object, the request flags actually sent (`null` = not sent), the data file, limit, workers, and the machine (platform, CPUs). |
| `summary.json` | Item count, errors, accuracy (MCQ), latency p50 / p90 / p95 / mean overall and per category, and total input and output tokens. |
| `confusion_matrix.csv` | MCQ only: gold letter against predicted letter. |

Fields in `results.jsonl`:

| Field | Meaning |
|---|---|
| `config_id`, `model`, `temperature` | Which&nbsp;configuration&nbsp;answered |
| `Unique_Serial`, `subject_name`, `gold`, `pred` | MCQ: the question, its subject, the correct and predicted letter |
| `id`, `category`, `calls` | Tool call: the case, its category, the tool calls made |
| `text`, `stop_reason` | The model's reply and why it stopped |
| `total_ms` | Request time, timed with `time.perf_counter_ns()` around the SDK call only |
| `input_tokens`, `output_tokens` | Tokens&nbsp;used |
| `error` | Safe error text (type, status, request id, short message), or empty |

### CLI

```
python src/<mcq|tool>/providers/<provider>.py --config-id ID
              [--run-id ID] [--limit N] [--workers N] [--runs-dir DIR] ...
```

| Flag | Default | Notes |
|---|---|---|
| `--config-id` | required | A `config_id` in `config/config.jsonl` |
| `--run-id` | UTC&nbsp;timestamp | Reuse an ID to resume: only missing or failed items are redone, so finished items are not billed again |
| `--limit` | all&nbsp;items | Run only the first N items. Use `--limit 20` for smoke tests |
| `--workers` | 4 | Parallel&nbsp;requests |
| `--timeout` | 600&nbsp;s | Per&nbsp;request |
| `--runs-dir` | `$OUTPUT_ROOT/runs`,&nbsp;else `runs/` | Output&nbsp;root |
| `--config` | `$PROVIDER_CONFIG_PATH`, else `config/config.jsonl` | Config&nbsp;file |
| `--data`, `--shuffle`, `--seed` | `$DATASET_PATH`, else `data/bnmmlu_test_set.csv` | MCQ&nbsp;only |
| `--testset`, `--tools`, `--categories` | `tools-test/dataset.jsonl`, `tools-test/tools.json`, all | Tool&nbsp;call&nbsp;only |

### Run locally

Run from the repo root with the project's virtual environment active
(`source .venv/bin/activate`, after `uv sync`).

```bash
# list every config without calling an API, then one billed request per config
python scripts/smoke_configs.py
python scripts/smoke_configs.py --run

# 20-item smoke test
python src/mcq/providers/gemini.py --config-id gemini-3.8-flash-thinking-default-on-effort-low --limit 20
python src/tool/providers/claude.py --config-id claude-sonnet-5-5-thinking-off-effort-low --limit 20
```

Tests mock every provider call, so they never use a paid API:

```bash
pytest -q
black --check src scripts tests
```

Once runs are in `runs/`, scoring them into CSVs and charts is covered in
[`mcq/README.md`](mcq/README.md), [`tool/README.md`](tool/README.md) and
[`../results/README.md`](../results/README.md).
