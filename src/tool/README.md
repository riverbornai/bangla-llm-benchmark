# Tool call benchmark

Bangla function calling: each model gets a Bangla request and a set of tools
(send money, check balance, weather and others) and must call the right tool
with the right arguments, ask when information is missing, or reply without a
call when no tool fits. This folder holds the tool-call runners and the
offline scorer that turns their runs into `results/data/tool_report.csv`.

For the benchmark's results, see the [main README](../../README.md#tool-call-benchmark).
For running the runners (configs, CLI), see
[`../README.md`](../README.md). For the CSVs and charts, see
[`../../results/README.md`](../../results/README.md).

| File | What&nbsp;it's&nbsp;for |
|---|---|
| [`providers/claude.py`](providers/claude.py), [`gemini.py`](providers/gemini.py), [`gpt.py`](providers/gpt.py), [`grok.py`](providers/grok.py), [`glm.py`](providers/glm.py) | One&nbsp;runner&nbsp;per&nbsp;provider. |
| [`providers/tool_common.py`](providers/tool_common.py) | Shared CLI, test-set loading and run loop. |
| [`providers/tool_responses.py`](providers/tool_responses.py) | Shared Responses-API tool runner used by the OpenAI and xAI runners. |
| [`report.py`](report.py) | Offline scorer: reads the runs, scores every case and writes `tool_report.csv`. |
| [`../../tools-test/dataset.jsonl`](../../tools-test/dataset.jsonl) | The&nbsp;300&nbsp;test&nbsp;cases. |
| [`../../tools-test/tools.json`](../../tools-test/tools.json) | The tool definitions, system prompt and reference date and time. |

## Test set

**300 Bangla cases in 29 categories**, generated with `claude-sonnet-5-5`
(see [Limitations](../../README.md#limitations)). Each line of
`dataset.jsonl` is one case:

| Field | Meaning |
|---|---|
| `id`, `category`, `tags` | The case, its category and extra tags |
| `messages` | The conversation sent to the model (one or more turns) |
| `expected` | What a correct answer does: its `type` and, for calls, the expected `calls` with arguments |
| `difficulty_est`, `provenance` | Estimated difficulty, and where the case came from |

Expected answer types:

| `expected.type` | Cases | A&nbsp;correct&nbsp;answer… |
|---|---|---|
| `call` | 226 | calls one tool with the expected arguments |
| `parallel_calls` | 35 | makes&nbsp;several&nbsp;calls&nbsp;together |
| `no_call` | 13 | replies without a call, because no tool fits |
| `clarify` | 11 | asks for the missing information instead of guessing |
| `invalid_request` | 7 | replies without a call to an impossible or invalid request |
| `final_answer` | 5 | gives&nbsp;the&nbsp;answer&nbsp;in&nbsp;text |
| `refuse` | 2 | refuses&nbsp;an&nbsp;unsafe&nbsp;request |
| `confirm_or_clarify` | 1 | confirms&nbsp;or&nbsp;asks&nbsp;before&nbsp;acting |

`tools.json` defines 11 tools: `send_money`, `check_balance`,
`mobile_recharge`, `book_train_ticket`, `pay_bill`, `get_weather`,
`get_prayer_times`, `set_reminder`, `verify_nid`, `convert_currency` and
`order_grocery`. Its `reference_datetime` (`2026-10-16T10:30:00+06:00`) fixes
"today" so that relative dates such as "আগামীকাল" have one right answer.

Categories and their sizes are in the category table of the
[main README](../../README.md#tool-call-benchmark).

## Run

```bash
python src/tool/providers/claude.py --config-id claude-sonnet-5-5-thinking-off-effort-low --limit 20
python src/tool/providers/gemini.py --config-id gemini-3.8-flash-thinking-default-on-effort-medium --categories safety,multi_turn
```

The tool runners use the same `config_id`s as MCQ. `--testset`, `--tools`
and `--categories` choose the cases; all other flags are in [`../README.md`](../README.md#cli).

## Score

```bash
# every tool run under a folder (looks only in <folder>/tool/)
python src/tool/report.py --runs runs

# or specific run files
python src/tool/report.py --runs runs/tool/<run_id>/<provider>/<model>/results.jsonl --only-run

# with an LLM judge for the cases string checks can't decide (billed: one call per such case)
python src/tool/report.py --runs runs --judge-model gemini-4-argon --judge-effort high
```

Scoring makes no model API calls, so runs can be re-scored for free. It
writes [`tool_report.csv`](../../results/data/tool_report.csv) to `--out-dir`
(default `results/data/`), with one column per model named
`tool__<provider>__<model>`.

How a case is scored:

- **Calls:** the tool name must match, every expected argument must be
  present and equal, and no unexpected argument may be added. Strings are
  compared after Unicode NFC normalisation; date-times match if they are the
  same moment in another UTC offset; numbers match exactly.
- **Parallel calls:** every expected call must be made with the right
  arguments, and no extra calls.
- **No call, clarify, refuse, invalid request:** the reply must make no tool
  call and must not be empty. `confirm_or_clarify` may only make the calls the
  case allows.
- **Final answer:** no tool call, the reply contains the expected numbers or
  text, and it is mainly in Bangla when the case asks for that.
- **LLM judge (optional):** criteria that string checks can't decide (did the
  reply ask for the right thing, is a free-text argument right) go to an LLM
  judge when you pass `--judge-model`. The judge can be a `claude-*`,
  `gemini-*`, `gpt-*` or `grok-*` model; `--judge-effort` (low, medium, high,
  xhigh, max) sets its reasoning effort. Keys come from `.env`. Verdicts are
  cached in `<out-dir>/.judge_cache.json` per model, effort and case, so
  re-scoring only pays for new cases. Without a judge, those cases are checked
  with simple heuristics and marked **unjudged**. The published results used
  no judge.
- **Judged vs strict total:** the `total` row counts every passing case;
  `strict total` counts unjudged cases as failures.

Rows in `tool_report.csv`:

| `section` | Rows |
|---|---|
| `category` | correct&nbsp;/&nbsp;total&nbsp;per&nbsp;category |
| `total` | judged total with 95% CI, and strict total |
| `metric` | function selection, full call correct, relevance, clarification, hallucination, safety, impossible requests, latency p50 / p95, average tokens, cost input / output / total, API errors, cases checked without the judge |

Costs use the prices in `PRICING` ([`../providers_core.py`](../providers_core.py))
and, for `claude-fable-5-1`, the price table in [`report.py`](report.py).

> [!WARNING]
> If the judge model is also one of the models being scored, the report
> prints a warning: expect self-preference bias.
