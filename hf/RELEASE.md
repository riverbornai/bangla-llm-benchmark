# Hugging Face release

Two repos under the `riverborn` org:

| Repo | Type | Source folder |
|---|---|---|
| `riverborn/bangla-llm-benchmark-results` | Dataset | `hf/dist/results/` |
| `riverborn/bangla-llm-leaderboard` | Space (static) | `hf/dist/leaderboard/` |

Neither repo has BnMMLU question text. BnMMLU is gated: people request
access on its [Hugging Face page](https://huggingface.co/datasets/samanjoy2/BnMMLU),
and the authors approve it.

## 1. Build

```bash
uv sync
uv run python hf/build_hf_release.py
```

It reads only `results/data/*.csv` and `config/config.jsonl`. Open
`hf/dist/leaderboard/index.html` in a browser and check it.

## 2. Log in

Make a token with **write** access to the `riverborn` org at
https://huggingface.co/settings/tokens, then:

```bash
hf auth login
```

## 3. Upload as private and check

```bash
hf repos create riverborn/bangla-llm-benchmark-results --repo-type dataset --private
hf upload riverborn/bangla-llm-benchmark-results hf/dist/results . --repo-type dataset --commit-message "Release v1.0"

hf repos create riverborn/bangla-llm-leaderboard --repo-type space --space-sdk static --private
hf upload riverborn/bangla-llm-leaderboard hf/dist/leaderboard . --repo-type space --commit-message "Release v1.0"
```

Check on the Hub:

- [ ] The Dataset Viewer shows all 4 configs (`mcq_leaderboard` is the default).
- [ ] `load_dataset("riverborn/bangla-llm-benchmark-results", "mcq_leaderboard", split="test")` works.
- [ ] The Space shows the leaderboard. The MCQ, MCQ by category, Tool calls and Cost tabs work. Hover tooltips work.
- [ ] The links on the Space page and the dataset card open.

## 4. Make public and tag

Set both repos to **Public** in each repo's Settings page. Then tag the dataset:

```bash
hf repos tag create riverborn/bangla-llm-benchmark-results v1.0 --repo-type dataset -m "Benchmark v1.0, tested 26 October - 15 November 2026"
```

## Upload without the CLI

You can also create both repos on huggingface.co and drag the files from
`hf/dist/results/` (keep the `data/` folder) and `hf/dist/leaderboard/` onto
each repo's "Upload files" page.

## 5. After release

- Make a collection "Bangla LLM Benchmark" with the Space and the results dataset.
- Add the Hugging Face links to the GitHub README, `CITATION.cff` and the riverborn.com research page.

## New benchmark version

Run the benchmark and score it, then run `uv run python hf/build_hf_release.py`
again and upload both folders. Update the result tables and findings in
`hf/templates/dataset_card.md` and the key findings in
`hf/templates/leaderboard.html` by hand. Then tag the new version (`v1.1`).
