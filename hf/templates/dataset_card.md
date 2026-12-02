---
pretty_name: Bangla LLM Benchmark Results
language:
  - bn
license: cc-by-4.0
task_categories:
  - question-answering
  - text-generation
size_categories:
  - n<1K
tags:
  - benchmark
  - leaderboard
  - llm
  - llm-evaluation
  - function-calling
  - tool-use
  - bnmmlu
  - bangla
  - bengali
  - evaluation
configs:
  - config_name: mcq_leaderboard
    default: true
    data_files:
      - split: test
        path: data/mcq_leaderboard.parquet
  - config_name: mcq_by_category
    data_files:
      - split: test
        path: data/mcq_by_category.parquet
  - config_name: tool_leaderboard
    data_files:
      - split: test
        path: data/tool_leaderboard.parquet
  - config_name: tool_by_category
    data_files:
      - split: test
        path: data/tool_by_category.parquet
---

# Bangla LLM Benchmark: Results

Results of an open benchmark of **13 hosted large language models (LLMs)** on
Bangla: **2,050 multiple-choice exam questions (MCQ)** in 6 subject
categories, and **300 function-calling (tool-use) cases** in 29 categories,
measured for accuracy, latency and cost. Tested between **26 October and
15 November 2026**.

- 📈 **Interactive report:** [riverborn.com/research/bangla-llm-benchmark](https://riverborn.com/research/bangla-llm-benchmark)
- 🏆 **Leaderboard:** [riverborn/bangla-llm-leaderboard](https://huggingface.co/spaces/riverborn/bangla-llm-leaderboard)
- 💻 **Code, method and full report:** [github.com/riverbornai/bangla-llm-benchmark](https://github.com/riverbornai/bangla-llm-benchmark)
- 🏢 **Research by:** [Riverborn Limited](https://riverborn.com), Dhaka, Bangladesh
- 🔖 **DOI (all versions):** [10.5281/zenodo.24728386](https://doi.org/10.5281/zenodo.24728386)

This repository has **no MCQ question text**. The questions come from
[BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU), a gated dataset:
request access on its Hugging Face page, and the authors must approve it.

## The short answer

- **Most accurate on MCQ:** Google `gemini-4-argon` (high effort) at 86.1%.
- **Same MCQ accuracy for less:** `gemini-4-argon` (medium) is statistically tied at 85.5%, for $2.07 per run instead of $11.11 (5.4× cheaper).
- **Most accurate on tool calls:** Anthropic `claude-sonnet-5-5` at 98.3%, with the lowest p95 latency (4.43 s).
- **Cheapest:** OpenAI `gpt-6-luna`, at $0.19 per MCQ run and $0.10 per tool-call run.

## Key findings

1. **MCQ leader.** `gemini-4-argon` (high) leads at 86.1% [84.5–87.5]. 4 other configurations are statistically tied (overlapping 95% intervals).
2. **Same accuracy, less cost.** `gemini-4-argon` (medium) is tied with the leader at 85.5% for $2.07 per run, 5.4× cheaper than `gemini-4-argon` (high) at $11.11.
3. **Effort buys little on MCQ.** A higher effort gives `gemini-3.8-flash` +0.2 points for 2.2× the cost, and `grok-4.7` −0.2 points for 2.1×.
4. **Bengali separates models.** Scores in the Bengali category span 34.7% to 85.8%. `claude-haiku-5-5` (34.7%) and `glm-5.3-flash` (41.4%) are weakest.
5. **Tool-call leader.** `claude-sonnet-5-5` leads at 98.3% [96.2–99.3] with the lowest p95 latency (4.43 s). 5 others are statistically tied.
6. **Hardest tool-call category.** On `ultra_complex` (24 cases), scores run from 100% (`gemini-4-argon`) to 29.2% (`gpt-6-luna`). Every OpenAI model is below 50%.

## Results

Higher accuracy is better. Brackets show the 95% confidence interval.
Latency is p95, in seconds. Cost is the total for one full run, in USD.

### MCQ (2,050 questions)

Accuracy is over all 2,050 questions, so a failed API call counts as wrong.
Each question has 4 options, so random guessing scores 25%.

| # | Provider | Model | Thinking | Effort | Accuracy [95% CI] | API errors | p95 latency | Cost per run |
|---|---|---|---|---|---|---|---|---|
| 1 | Google | `gemini-4-argon` | on | high | **86.1%** [84.5–87.5] | 3 | 29.67 s | $11.11 |
| 2 | Google | `gemini-3.8-flash` | on | high | 85.6% [84.0–87.0] | 0 | 22.29 s | $4.83 |
| 3 | Google | `gemini-4-argon` | on | medium | 85.5% [83.9–87.0] | 1 | 36.02 s | $2.07 |
| 4 | Google | `gemini-3.8-flash` | on | medium | 85.4% [83.8–86.8] | 1 | 9.54 s | $2.20 |
| 5 | Anthropic | `claude-opus-5-5` | on | medium | 83.1% [81.4–84.7] | 1 | 4.99 s | $8.51 |
| 6 | OpenAI | `gpt-6.1-sol` | on | high | 82.9% [81.2–84.4] | 0 | 13.75 s | $3.65 |
| 7 | OpenAI | `gpt-6-astra` | on | medium | 82.7% [81.0–84.3] | 0 | 7.65 s | $10.77 |
| 8 | OpenAI | `gpt-6.1-terra` | on | medium | 82.0% [80.2–83.6] | 0 | 4.84 s | $1.67 |
| 9 | xAI | `grok-4.7` | on | low | 78.5% [76.7–80.2] | 0 | 52.53 s | $17.02 |
| 10 | xAI | `grok-4.7` | on | high | 78.3% [76.5–80.1] | 6 | 218.39 s | $35.66 |
| 11 | OpenAI | `gpt-6-luna` | on | medium | 78.1% [76.3–79.8] | 0 | 5.51 s | **$0.19** |
| 12 | Anthropic | `claude-sonnet-5-5` | on | high | 77.0% [75.1–78.7] | 0 | 4.26 s | $6.03 |
| 13 | Zhipu AI | `glm-5.3` | on | high | 75.3% [73.4–77.1] | 46 | 42.12 s | $6.17 |
| 14 | Zhipu AI | `glm-5.3-flash` | on | high | 72.7% [70.8–74.6] | 8 | 33.21 s | $0.77 |
| 15 | Anthropic | `claude-sonnet-5-5` | off | low | 69.8% [67.8–71.8] | 0 | **1.60 s** | $2.11 |
| 16 | Anthropic | `claude-haiku-5-5` | on | medium | 63.3% [61.2–65.4] | 0 | 3.24 s | $0.22 |

`claude-fable-5-1` was not run on MCQ because its cost did not fit our
budget. It is in the tool-call results only.

### Tool calls (300 cases)

| # | Provider | Model | Effort | Accuracy [95% CI] | Strict accuracy | API errors | p95 latency | Cost per run |
|---|---|---|---|---|---|---|---|---|
| 1 | Anthropic | `claude-sonnet-5-5` | medium | **98.3%** [96.2–99.3] | 78.7% | 0 | **4.43 s** | $4.70 |
| 2 | Anthropic | `claude-fable-5-1` | medium | 97.7% [95.3–98.9] | 78.3% | 0 | 10.24 s | $23.56 |
| 3 | Google | `gemini-4-argon` | medium | 97.3% [94.8–98.6] | 78.0% | 7 | 30.66 s | $2.21 |
| 4 | Google | `gemini-3.8-flash` | medium | 95.0% [91.9–96.9] | 75.7% | 7 | 34.11 s | $1.55 |
| 5 | Anthropic | `claude-opus-5-5` | medium | 94.7% [91.5–96.7] | 75.0% | 0 | 6.82 s | $9.62 |
| 6 | OpenAI | `gpt-6.1-sol` | medium | 94.7% [91.5–96.7] | 74.7% | 0 | 7.06 s | $1.90 |
| 7 | OpenAI | `gpt-6-astra` | medium | 93.7% [90.3–95.9] | 73.7% | 0 | 6.90 s | $9.48 |
| 8 | OpenAI | `gpt-6.1-terra` | medium | 93.7% [90.3–95.9] | 73.3% | 0 | 4.98 s | $0.96 |
| 9 | xAI | `grok-4.7` | medium | 93.7% [90.3–95.9] | 75.0% | 0 | 24.96 s | $3.78 |
| 10 | Anthropic | `claude-haiku-5-5` | medium | 93.3% [89.9–95.6] | 73.7% | 0 | 5.10 s | $0.25 |
| 11 | Zhipu AI | `glm-5.3` | high | 92.0% [88.4–94.6] | 73.0% | 0 | 20.38 s | $2.88 |
| 12 | OpenAI | `gpt-6-luna` | medium | 91.3% [87.6–94.0] | 71.7% | 0 | 6.11 s | **$0.10** |
| 13 | Zhipu AI | `glm-5.3-flash` | high | 89.0% [85.0–92.1] | 70.7% | 0 | 15.14 s | $0.31 |

**The true tool-call score lies between strict and judged accuracy.** For
55–61 cases per model, the right answer depends on wording (did the reply ask
for the missing information, is a free-text argument right). Simple
heuristics scored these cases, not an LLM judge. Judged accuracy counts them
as passed when the heuristic agreed. Strict accuracy counts them all as
failed.

## Configs

| Config | Rows | Contents |
|---|---|---|
| `mcq_leaderboard` | 16 | One row per MCQ configuration: provider, model, thinking, effort, correct answers, accuracy with 95% Wilson CI, accuracy on answered questions, API errors, coverage, latency p50 / p90 / p95, tokens, cost per run |
| `mcq_by_category` | 96 | Accuracy for each configuration in each of the 6 categories |
| `tool_leaderboard` | 13 | One row per model: judged and strict accuracy with 95% CI, API errors, heuristic-scored cases, function selection, full call, no-call, clarification, hallucination, safety and invalid-request counts, latency p50 / p95, average tokens, cost |
| `tool_by_category` | 377 | Correct cases and accuracy for each model in each of the 29 categories |

Accuracy, coverage and CI columns are fractions from 0 to 1. Each count
(`*_count`) has its total in the matching `*_total` column. `rank` is the
position in the leaderboard. For tool calls, models with the same accuracy
keep the order of the source report.

## Usage

```python
from datasets import load_dataset

mcq = load_dataset("riverborn/bangla-llm-benchmark-results", "mcq_leaderboard", split="test")
print(mcq.to_pandas()[["rank", "provider", "model", "effort", "accuracy", "cost_usd"]])

tool = load_dataset("riverborn/bangla-llm-benchmark-results", "tool_leaderboard", split="test")
print(tool.to_pandas()[["rank", "model", "accuracy", "strict_accuracy", "latency_p95_s"]])
```

To run the benchmark yourself or add a model, use the scripts in the
[GitHub repository](https://github.com/riverbornai/bangla-llm-benchmark#reproduce-it).

## Method

### Test set

- **MCQ:** 2,050 Bangla multiple-choice questions, 50 from each of 41
  subjects, grouped into 6 categories (Sciences 600, Bengali 150, Math &
  Logic 300, Technology 150, Business & Economics 350, Humanities & Social
  500). They come from the `hard` subset of
  [BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU). We drew a
  10,000-question sample from it (at least 50 per subject, seed 42), then
  50 questions at random from each subject. The draw was random on purpose
  and the question IDs are not published. A rerun draws a new set of 2,050
  with the same design.
- **Tool calls:** 300 Bangla requests in 29 categories, with tool definitions
  such as send money, check balance and weather. They cover Bangla digits,
  number words, dates, romanized and code-mixed text, missing information,
  safety and multi-turn requests. The cases are in the
  [GitHub repository](https://github.com/riverbornai/bangla-llm-benchmark/tree/main/tools-test).
- Every configuration answered the same items.

### Metrics

- **MCQ accuracy:** correct answers ÷ all 2,050 questions. A question whose
  API call failed counts as wrong. The 95% CI is a Wilson score interval.
- **Tool-call accuracy:** correct cases ÷ 300, as judged by the scorer, with
  the interval from the report. **Strict accuracy** counts every case the
  scorer could not judge as a failure.
- **Latency:** time from sending the request to receiving the full reply,
  including the network round trip and the model's thinking time.
- **Cost per run:** each provider's list price per 1M input and output
  tokens, applied to the tokens one full run used.
- Two results whose intervals overlap are **statistically tied**.

### Setup

- **Prompts and settings:** every model got the same system prompt and
  question format. Temperature was 0 where the provider accepts it, and not
  sent otherwise. MCQ tested several effort levels for some models. Tool
  calls ran each model once at medium effort. `glm-5.3` and `glm-5.3-flash`
  have no medium level and always run at high.
- **Scoring:** the model answers each MCQ with one letter (A–D). Tool calls
  are scored offline, mostly by exact checks of the tool name and arguments.
- **Environment:** Google Cloud Run in `us-central1` (Iowa, United States),
  between 26 October and 15 November 2026. Each configuration was run once.
  The number of parallel requests differed between MCQ runs (1 to 100
  workers); every tool-call run used 4.

## Limitations

- **Possible generator bias.** The tool-call cases were generated with
  `claude-sonnet-5-5`, which ranks first on tool calls. Claude models may
  have an advantage on cases written in their own style.
- **Heuristic scoring.** No LLM judge checked the 55–61 wording-dependent
  tool-call cases per model, so judged accuracy may be too generous and
  strict accuracy too harsh.
- **Hard subset.** BnMMLU's `hard` subset keeps the questions that evaluated
  models most often got wrong, so these accuracies are lower than on the
  full BnMMLU. The BnMMLU card calls it a preliminary version.
- **Random draw.** The 2,050 questions were drawn at random and their IDs are
  not published, so a rerun will differ slightly.
- **One run per configuration.** Run-to-run variance is unknown.
- **Latency depends on our setup.** It includes the network distance from
  `us-central1` and the number of parallel workers.
- **Small categories.** Several tool-call categories have fewer than 10
  cases. Read them as signals, not rankings.
- **A snapshot.** Providers update their models and prices often. Run the
  benchmark again before you make a purchase decision.

## Conflict of interest

Riverborn Limited designed, ran and funded this benchmark, and paid for all
API usage. We have no commercial relationship with any provider that we
tested: we are not a partner, reseller or investor of any of them. No
provider sponsored or reviewed this benchmark before publication.

## License

- **Results in this repository** and the tool-call cases on GitHub:
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Benchmark code** on GitHub: MIT.
- **MCQ questions:** not included. Get them from
  [BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU) after the
  authors approve your access request, and follow its terms.

## Citation

If you use these results, cite the benchmark and the
[BnMMLU dataset](https://huggingface.co/datasets/samanjoy2/BnMMLU).
DOI (all versions): [10.5281/zenodo.24728386](https://doi.org/10.5281/zenodo.24728386).

```bibtex
@software{riverborn2026banglallm,
  title     = {Bangla LLM Benchmark: Hosted Large Language Models on Bangla MCQ (BnMMLU) and Function Calling},
  author    = {Uddin, Md Nasim and Islam, Md Saiful and Uddin, Md Nasher and Sheikh, Md Akram},
  publisher = {Zenodo},
  year      = {2026},
  doi       = {10.5281/zenodo.24728386},
  url       = {https://doi.org/10.5281/zenodo.24728386},
  note      = {https://github.com/riverbornai/bangla-llm-benchmark}
}
```

## Authors

- **Md Nasim Uddin**, Riverborn Limited
- **Md Saiful Islam**, Riverborn Limited
- **Md Nasher Uddin**, Riverborn Limited
- **Md Akram Sheikh**, Riverborn Limited

## About Riverborn

[Riverborn Limited](https://riverborn.com) is an AI solutions company in
Dhaka, Bangladesh. We build agentic AI, generative AI and conversational AI
(voice, chat and RAG). Questions about this benchmark:
[hello@riverborn.com](mailto:hello@riverborn.com).
