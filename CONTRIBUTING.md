# Contributing

Pull requests are welcome: new providers, fixes to provider settings, and
corrections to the docs. If you work at one of the providers tested and think
your API was configured unfairly, please open an issue and we will rerun it.

## Setup

```bash
uv sync
cp .env.sample .env              # add the keys for the providers you run
uv run pytest -q                 # every provider call is mocked; no API is billed
uv run black --check src scripts tests
```

Use `uv` for dependencies (`uv add <package>`), not `pip`.

## Add a provider

1. **Configs.** Add one object per configuration to
   [`config/config.jsonl`](config/config.jsonl), with a unique `config_id`
   (`<model>-thinking-<default-on|off>[-effort-<level>]`), `provider`,
   `model`, `thinking`, `effort`, `max_tokens` and `temperature`. Document how
   the provider's thinking and effort flags work in
   [`config/providers.yaml`](config/providers.yaml), with doc links.
2. **Runners.** Add `src/mcq/providers/<name>.py` and
   `src/tool/providers/<name>.py`, following the existing ones
   (`common.py` and `tool_common.py` hold the CLI and run loop).
3. **Price.** Add the model's USD price per 1M input and output tokens to
   `PRICING` in [`src/providers_core.py`](src/providers_core.py).
4. **Key.** Add its environment variable to [`.env.sample`](.env.sample).
5. **Tests.** Add `tests/providers/test_<name>.py` and
   `tests/providers/test_tool_<name>.py` with mocked responses.

Rules that keep the comparison fair:

- Every model gets the same system prompt and question format.
- `temperature` is `0`. If a provider rejects it, set `"temperature": null`
  for that config and note in `config/providers.yaml` that its runs are not
  strictly deterministic.
- If a provider doesn't support the `thinking` or `effort` flag, don't send
  it; it is recorded as `null` in `run_config.json`.
- With thinking on or effort `high`/`max`, use `max_tokens` 32768.
- No retries: each item is one timed request (`time.perf_counter_ns()`
  around the SDK call only), and a failure is recorded as an error.
- Never log API keys, request headers or full provider responses.

## Data

Never commit BnMMLU questions (`data/` is gitignored). The dataset is gated:
everyone gets it from [Hugging Face](https://huggingface.co/datasets/samanjoy2/BnMMLU)
with access approved by its authors.

## Style

Python 3.12 with type hints, formatted with Black.
