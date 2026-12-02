# Bangla LLM Benchmark

![models: 13](https://img.shields.io/badge/models-13-2a78d6)
![MCQ questions: 2,050](https://img.shields.io/badge/MCQ%20questions-2%2C050-1baf7a)
![tool-call cases: 300](https://img.shields.io/badge/tool--call%20cases-300-1baf7a)
![MCQ configurations: 16](https://img.shields.io/badge/MCQ%20configurations-16-4a3aa7)
![best MCQ: gemini-4-argon 86.1%](https://img.shields.io/badge/best%20MCQ-gemini--4--argon%2086.1%25-008300)
![best tool call: claude-sonnet-5-5 98.3%](https://img.shields.io/badge/best%20tool%20call-claude--sonnet--5--5%2098.3%25-008300)
![cheapest MCQ run: gpt-6-luna $0.19](https://img.shields.io/badge/cheapest%20MCQ%20run-gpt--6--luna%20%240.19-008300)
![Tested: Oct-Nov 2026](https://img.shields.io/badge/tested-Oct%E2%80%93Nov%202026-eda100)
[![License: MIT](https://img.shields.io/badge/license-MIT-e87ba4)](LICENSE)
[![Research by Riverborn Limited](https://img.shields.io/badge/research%20by-Riverborn%20Limited-0b0b0b)](https://riverborn.com)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24728386.svg)](https://doi.org/10.5281/zenodo.24728386)

**A benchmark of 13 hosted large language models (LLMs) on Bangla: 2,050
multiple-choice exam questions (MCQ) in 6 subject categories, and 300
function-calling (tool-use) cases in 29 categories, measured for accuracy,
latency and cost.**

Models tested: Anthropic `claude-fable-5-1` (tool calls only), `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`; Google `gemini-4-argon`, `gemini-3.8-flash`; OpenAI `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.1-terra`, `gpt-6-luna`; xAI `grok-4.7`; Zhipu AI `glm-5.3`, `glm-5.3-flash`.


Results are also on Hugging Face: the [results dataset](https://huggingface.co/datasets/riverborn/bangla-llm-benchmark-results) and an interactive [leaderboard](https://huggingface.co/spaces/riverborn/bangla-llm-leaderboard).

> [!NOTE]
> **Research by [Riverborn Limited](https://riverborn.com)**, an AI solutions
> company from Dhaka, Bangladesh. We build agentic AI, generative AI and
> conversational AI (voice, chat and RAG). If you need help choosing a
> language model or building an AI product for Bangla,
> **[book a call](https://riverborn.com/#book)** or email
> **[hello@riverborn.com](mailto:hello@riverborn.com)**.

> [!WARNING]
> Results reflect each provider's API as it behaved when we tested it.
> Vendors update models and prices often, so check the
> [exact model settings](#providers-and-exact-model-versions) and rerun the
> benchmark before relying on these numbers.


## Table of contents

- [Results](#results)
  - [MCQ benchmark](#mcq-benchmark)
  - [Tool call benchmark](#tool-call-benchmark)
  - [Key findings](#key-findings)
- [Metrics](#metrics)
- [Methodology](#methodology)
  - [Test set](#test-set) and [evaluation](#evaluation)
  - [Test environment](#test-environment)
  - [Providers and exact model versions](#providers-and-exact-model-versions)
  - [Limitations](#limitations)
- [Reproduce it](#reproduce-it)
- [Add a provider](#add-a-provider)
- [Repository layout](#repository-layout)
- [Authors](#authors) · [About Riverborn](#about-riverborn)
- [License](#license) · [Citation](#citation)

---

## Results

> [!TIP]
> **In short:** on MCQ, `gemini-4-argon` (high) scores highest (86.1%) and
> `gemini-4-argon` (medium) is statistically tied with it at 5.4× lower cost
> than `gemini-4-argon` (high) ($2.07 against $11.11 per run).
> On tool calls, `claude-sonnet-5-5` scores highest (98.3%) with the lowest
> p95 latency, and `gemini-3.8-flash` is statistically tied with it at 3.0× lower cost
> than `claude-sonnet-5-5` ($1.55 against $4.70 per run).
> `gpt-6-luna` is the cheapest run in both benchmarks ($0.19 for MCQ, $0.10 for tool calls). See
> [Key findings](#key-findings).

Higher accuracy is better. Brackets show the **[95% confidence interval (CI)](#confidence-intervals)**.
Latency is p95 in seconds. Cost is the total for one full run of the
benchmark, in USD. Bold marks the best value in a column.

> [!IMPORTANT]
> **Latency depends on our setup, not only on the model.** Every latency
> figure includes the network round trip from our client to each provider's
> servers, and the model's own thinking time. All runs were executed from
> Google Cloud Run in `us-central1` (Iowa, United States); a client elsewhere,
> for example in Bangladesh, will see different latency. The number of parallel requests also differed
> between MCQ runs (from 1 to 100 workers in the run configs), which can add
> queueing or rate-limit delays; every tool-call run used 4. Treat latency as
> what a client in that setup saw, not as each provider's best-case speed.
> Accuracy and cost do not depend on location.

### MCQ benchmark

#### Accuracy per model

![MCQ accuracy per model: bar chart of accuracy over all questions for 16 configurations, sorted high to low, axis 60 to 90 percent](results/plots/mcq_accuracy_bar.png)

Accuracy is over all 2,050 questions, so failed API calls count as wrong. Confidence intervals are Wilson score intervals computed from accuracy and the number of questions (the data file has none). API errors are questions where the provider call failed (share of 2,050 in brackets); they count as wrong, so `glm-5.3`'s 46 errors cost it up to 2.2 points.

Each question has 4 options, so random guessing scores **25%**. Every configuration is far above that.

| # | Provider | Model | Thinking | Effort | Accuracy&nbsp;[95%&nbsp;CI] | API&nbsp;errors | p95&nbsp;latency | Cost&nbsp;per&nbsp;run |
|---|---|---|---|---|---|---|---|---|
| 🥇 | Google | `gemini‑4‑argon` | default&nbsp;on | high | **86.1%**&nbsp;[84.5–87.5] | 3&nbsp;(0.1%) | 29.67&nbsp;s | $11.11 |
| 🥈 | Google | `gemini‑3.8‑flash` | default&nbsp;on | high | 85.6%&nbsp;[84.0–87.0] | 0 | 22.29&nbsp;s | $4.83 |
| 🥉 | Google | `gemini‑4‑argon` | default&nbsp;on | medium | 85.5%&nbsp;[83.9–87.0] | 1&nbsp;(0.0%) | 36.02&nbsp;s | $2.07 |
| 4 | Google | `gemini‑3.8‑flash` | default&nbsp;on | medium | 85.4%&nbsp;[83.8–86.8] | 1&nbsp;(0.0%) | 9.54&nbsp;s | $2.20 |
| 5 | Anthropic | `claude‑opus‑5‑5` | default&nbsp;on | medium | 83.1%&nbsp;[81.4–84.7] | 1&nbsp;(0.0%) | 4.99&nbsp;s | $8.51 |
| 6 | OpenAI | `gpt‑6.1‑sol` | default&nbsp;on | high | 82.9%&nbsp;[81.2–84.4] | 0 | 13.75&nbsp;s | $3.65 |
| 7 | OpenAI | `gpt‑6‑astra` | default&nbsp;on | medium | 82.7%&nbsp;[81.0–84.3] | 0 | 7.65&nbsp;s | $10.77 |
| 8 | OpenAI | `gpt‑6.1‑terra` | default&nbsp;on | medium | 82.0%&nbsp;[80.2–83.6] | 0 | 4.84&nbsp;s | $1.67 |
| 9 | xAI | `grok‑4.7` | default&nbsp;on | low | 78.5%&nbsp;[76.7–80.2] | 0 | 52.53&nbsp;s | $17.02 |
| 10 | xAI | `grok‑4.7` | default&nbsp;on | high | 78.3%&nbsp;[76.5–80.1] | 6&nbsp;(0.3%) | 218.39&nbsp;s | $35.66 |
| 11 | OpenAI | `gpt‑6‑luna` | default&nbsp;on | medium | 78.1%&nbsp;[76.3–79.8] | 0 | 5.51&nbsp;s | **$0.19** |
| 12 | Anthropic | `claude‑sonnet‑5‑5` | default&nbsp;on | high | 77.0%&nbsp;[75.1–78.7] | 0 | 4.26&nbsp;s | $6.03 |
| 13 | Zhipu&nbsp;AI | `glm‑5.3` | default&nbsp;on | high | 75.3%&nbsp;[73.4–77.1] | 46&nbsp;(2.2%) | 42.12&nbsp;s | $6.17 |
| 14 | Zhipu&nbsp;AI | `glm‑5.3‑flash` | default&nbsp;on | high | 72.7%&nbsp;[70.8–74.6] | 8&nbsp;(0.4%) | 33.21&nbsp;s | $0.77 |
| 15 | Anthropic | `claude‑sonnet‑5‑5` | off | low | 69.8%&nbsp;[67.8–71.8] | 0 | **1.60&nbsp;s** | $2.11 |
| 16 | Anthropic | `claude‑haiku‑5‑5` | default&nbsp;on | medium | 63.3%&nbsp;[61.2–65.4] | 0 | 3.24&nbsp;s | $0.22 |

> [!NOTE]
> **`claude-fable-5-1` was not tested on MCQ** because of budget limitations: a full MCQ run would cost too much for this study. Its list price is $10 / $50 per 1M input / output tokens, 5× `claude-sonnet-5-5` and 2.5× `claude-opus-5-5`, and its 300-case tool-call run already cost $23.56, the most of any model. It appears in the tool-call results only.

#### Accuracy vs latency

![MCQ accuracy versus p95 latency on a log scale, bubble area proportional to cost per run](results/plots/mcq_accuracy_latency_bubble.png)

Log-scale latency on x; bubble area = cost per run (smallest bubbles enlarged to stay visible).

#### Cost vs accuracy

![MCQ accuracy versus cost per run on a log scale; the Pareto frontier line connects configurations no cheaper configuration beats on accuracy, dashed rings mark dominated configurations](results/plots/mcq_cost_accuracy.png)

Cost per run is on a log scale (x); accuracy is on y.

- **Solid line: the Pareto frontier.** It joins the configurations that no cheaper configuration matches or beats on accuracy: `gpt-6-luna` (medium), `gpt-6.1-terra` (medium), `gemini-4-argon` (medium), `gemini-3.8-flash` (high), `gemini-4-argon` (high). Following the line to the right shows how much more each extra point of accuracy costs.
- **Dashed ring: dominated.** At least one cheaper configuration scores as high or higher, so on cost and accuracy alone there is no reason to pick it.
- **Why flagships carry rings.** A higher price did not buy higher Bangla MCQ accuracy here. `gemini-4-argon` (medium) (85.5%, $2.07) beats `claude-opus-5-5` (medium) (83.1%, $8.51), `gpt-6.1-sol` (high) (82.9%, $3.65) and `gpt-6-astra` (medium) (82.7%, $10.77); `gpt-6.1-terra` (medium) (82.0%, $1.67) beats both `grok-4.7` runs (78.5% at $17.02, 78.3% at $35.66).

#### Accuracy by category

![MCQ accuracy by category: heatmap of 16 configurations (rows, sorted by mean category accuracy, best first) against six categories, darker cells mean higher accuracy](results/plots/mcq_category_heatmap.png)

Rows are alphabetical by provider, then model and effort (the heatmap above is sorted by mean accuracy); best per column in bold.

| Provider | Model&nbsp;(effort) | Sciences | Bengali | Math&nbsp;&&nbsp;Logic | Technology | Business&nbsp;&&nbsp;Economics | Humanities&nbsp;&&nbsp;Social |
|---|---|---|---|---|---|---|---|
| Anthropic | `claude‑haiku‑5‑5`&nbsp;(medium) | 72.3% | 34.7% | 74.0% | 68.0% | 55.7% | 58.6% |
| Anthropic | `claude‑opus‑5‑5`&nbsp;(medium) | 85.1% | 78.7% | 89.0% | 86.0% | 80.0% | 80.0% |
| Anthropic | `claude‑sonnet‑5‑5`&nbsp;(high) | 79.8% | 66.7% | 77.0% | 83.3% | 75.7% | 75.6% |
| Anthropic | `claude‑sonnet‑5‑5`&nbsp;(low,&nbsp;thinking&nbsp;off) | 77.5% | 53.3% | 66.3% | 80.0% | 65.1% | 68.0% |
| Google | `gemini‑3.8‑flash`&nbsp;(medium) | **87.0%** | 79.3% | 89.3% | 89.3% | 84.3% | 82.6% |
| Google | `gemini‑3.8‑flash`&nbsp;(high) | 86.7% | 77.3% | 88.7% | **90.7%** | 84.0% | **84.4%** |
| Google | `gemini‑4‑argon`&nbsp;(medium) | 86.3% | 85.3% | 89.0% | 88.0% | 82.6% | 84.0% |
| Google | `gemini‑4‑argon`&nbsp;(high) | **87.0%** | **85.8%** | **90.0%** | 87.3% | **85.7%** | 83.2% |
| OpenAI | `gpt‑6‑astra`&nbsp;(medium) | 85.0% | 75.3% | 85.7% | 86.0% | 80.6% | 81.0% |
| OpenAI | `gpt‑6‑luna`&nbsp;(medium) | 82.8% | 64.7% | 80.3% | 82.7% | 72.6% | 77.6% |
| OpenAI | `gpt‑6.1‑sol`&nbsp;(high) | 84.8% | 76.7% | 87.3% | 86.0% | 80.3% | 80.6% |
| OpenAI | `gpt‑6.1‑terra`&nbsp;(medium) | 85.0% | 72.7% | 85.0% | 84.7% | 80.3% | 79.6% |
| xAI | `grok‑4.7`&nbsp;(low) | 84.3% | 58.0% | 82.0% | 82.0% | 74.9% | 77.0% |
| xAI | `grok‑4.7`&nbsp;(high) | 84.8% | 53.4% | 81.7% | 85.8% | 76.3% | 76.2% |
| Zhipu&nbsp;AI | `glm‑5.3`&nbsp;(high) | 83.5% | 49.3% | 81.4% | 82.5% | 72.9% | 75.6% |
| Zhipu&nbsp;AI | `glm‑5.3‑flash`&nbsp;(high) | 81.0% | 41.4% | 79.7% | 80.7% | 67.7% | 70.1% |

#### Cost

| Provider | Model | Thinking | Effort | Input&nbsp;cost&nbsp;/&nbsp;1M&nbsp;tokens | Output&nbsp;cost&nbsp;/&nbsp;1M&nbsp;tokens | Input&nbsp;cost&nbsp;per&nbsp;run | Output&nbsp;cost&nbsp;per&nbsp;run | How&nbsp;firm | Total&nbsp;cost&nbsp;per&nbsp;run |
|---|---|---|---|---|---|---|---|---|---|
| Anthropic | `claude‑haiku‑5‑5` | default&nbsp;on | medium | $0.10 | $0.50 | $0.0952 | $0.1269 | exact | $0.2222 |
| Anthropic | `claude‑opus‑5‑5` | default&nbsp;on | medium | $4.00 | $20.00 | $3.8076 | $4.7061 | exact | $8.5137 |
| Anthropic | `claude‑sonnet‑5‑5` | default&nbsp;on | high | $2.00 | $10.00 | $1.9048 | $4.1262 | exact | $6.0310 |
| Anthropic | `claude‑sonnet‑5‑5` | off | low | $2.00 | $10.00 | $1.9007 | $0.2055 | exact | $2.1062 |
| Google | `gemini‑3.8‑flash` | default&nbsp;on | medium | $0.75 | $3.75 | $0.1913 | $2.0135 | exact | $2.2048 |
| Google | `gemini‑3.8‑flash` | default&nbsp;on | high | $0.75 | $3.75 | $0.1914 | $4.6414 | exact | $4.8328 |
| Google | `gemini‑4‑argon` | default&nbsp;on | medium | $2.00 | $10.00 | $1.4088 | $0.6600 | exact | $2.0688 |
| Google | `gemini‑4‑argon` | default&nbsp;on | high | $2.00 | $10.00 | $1.4061 | $9.7055 | exact | $11.1116 |
| OpenAI | `gpt‑6‑astra` | default&nbsp;on | medium | $10.00 | $50.00 | $3.8797 | $6.8936 | exact | $10.7733 |
| OpenAI | `gpt‑6‑luna` | default&nbsp;on | medium | $0.10 | $0.50 | $0.0367 | $0.1564 | exact | $0.1932 |
| OpenAI | `gpt‑6.1‑sol` | default&nbsp;on | high | $2.00 | $10.00 | $0.7349 | $2.9181 | exact | $3.6530 |
| OpenAI | `gpt‑6.1‑terra` | default&nbsp;on | medium | $1.00 | $5.00 | $0.3675 | $1.3007 | exact | $1.6682 |
| xAI | `grok‑4.7` | default&nbsp;on | low | $2.00 | $6.00 | $5.9989 | $11.0188 | exact | $17.0177 |
| xAI | `grok‑4.7` | default&nbsp;on | high | $2.00 | $6.00 | $5.9777 | $29.6788 | exact | $35.6565 |
| Zhipu&nbsp;AI | `glm‑5.3` | default&nbsp;on | high | $1.40 | $4.40 | $0.7012 | $5.4686 | exact | $6.1698 |
| Zhipu&nbsp;AI | `glm‑5.3‑flash` | default&nbsp;on | high | $0.15 | $0.50 | $0.0766 | $0.6931 | exact | $0.7697 |

Prices per 1M tokens come from `PRICING` in `src/providers_core.py` (marked **exact**). Input and output cost per run are token counts × those prices; they sum to the total cost per run in `mcq_report.csv` (largest difference $0.00005, from rounding).

### Tool call benchmark

#### Accuracy per model

![Tool call accuracy per model for 13 models, with 95% confidence interval error bars, axis 85 to 100 percent](results/plots/tool_accuracy_bar.png)

Judged accuracy over 300 cases, with intervals from the report; strict accuracy counts unjudged cases as failures. The accuracy axis starts at 85%, so gaps look larger than they are.

> [!IMPORTANT]
> **The true tool-call score lies between strict and judged accuracy.** 55–61
> cases per model depend on wording (did the reply ask for the missing
> information, is a free-text argument right), and no LLM judge checked them;
> simple heuristics did. Judged accuracy counts those cases as passed when the
> heuristic agreed, strict accuracy counts them all as failed, so the gap is
> 18.3–20.4 points for every model. The top three are the same on both
> measures. See [Evaluation](#evaluation).

> [!IMPORTANT]
> **Possible generator bias.** The 300 tool-call cases were generated with
> `claude-sonnet-5-5`, which ranks first here. Claude models, and
> `claude-sonnet-5-5` itself, may have an advantage on cases written in their
> own style, so read their scores with that in mind. The MCQ questions come
> from BnMMLU, not from a model. See [Limitations](#limitations).

API errors are cases where the provider call failed (share of 300 in brackets); they count as failures, so `gemini-4-argon` and `gemini-3.8-flash` each lost up to 2.3 points to them.

| # | Provider | Model | Effort | Accuracy&nbsp;[95%&nbsp;CI] | Strict&nbsp;accuracy | API&nbsp;errors | p95&nbsp;latency | Cost&nbsp;per&nbsp;run |
|---|---|---|---|---|---|---|---|---|
| 🥇 | Anthropic | `claude‑sonnet‑5‑5` | medium | **98.3%**&nbsp;[96.2–99.3] | 78.7% | 0 | **4.43&nbsp;s** | $4.70 |
| 🥈 | Anthropic | `claude‑fable‑5‑1` | medium | 97.7%&nbsp;[95.3–98.9] | 78.3% | 0 | 10.24&nbsp;s | $23.56 |
| 🥉 | Google | `gemini‑4‑argon` | medium | 97.3%&nbsp;[94.8–98.6] | 78.0% | 7&nbsp;(2.3%) | 30.66&nbsp;s | $2.21 |
| 4 | Google | `gemini‑3.8‑flash` | medium | 95.0%&nbsp;[91.9–96.9] | 75.7% | 7&nbsp;(2.3%) | 34.11&nbsp;s | $1.55 |
| 5 | Anthropic | `claude‑opus‑5‑5` | medium | 94.7%&nbsp;[91.5–96.7] | 75.0% | 0 | 6.82&nbsp;s | $9.62 |
| 6 | OpenAI | `gpt‑6.1‑sol` | medium | 94.7%&nbsp;[91.5–96.7] | 74.7% | 0 | 7.06&nbsp;s | $1.90 |
| 7 | OpenAI | `gpt‑6‑astra` | medium | 93.7%&nbsp;[90.3–95.9] | 73.7% | 0 | 6.90&nbsp;s | $9.48 |
| 8 | OpenAI | `gpt‑6.1‑terra` | medium | 93.7%&nbsp;[90.3–95.9] | 73.3% | 0 | 4.98&nbsp;s | $0.96 |
| 9 | xAI | `grok‑4.7` | medium | 93.7%&nbsp;[90.3–95.9] | 75.0% | 0 | 24.96&nbsp;s | $3.78 |
| 10 | Anthropic | `claude‑haiku‑5‑5` | medium | 93.3%&nbsp;[89.9–95.6] | 73.7% | 0 | 5.10&nbsp;s | $0.25 |
| 11 | Zhipu&nbsp;AI | `glm‑5.3` | high | 92.0%&nbsp;[88.4–94.6] | 73.0% | 0 | 20.38&nbsp;s | $2.88 |
| 12 | OpenAI | `gpt‑6‑luna` | medium | 91.3%&nbsp;[87.6–94.0] | 71.7% | 0 | 6.11&nbsp;s | **$0.10** |
| 13 | Zhipu&nbsp;AI | `glm‑5.3‑flash` | high | 89.0%&nbsp;[85.0–92.1] | 70.7% | 0 | 15.14&nbsp;s | $0.31 |

Effort is the reasoning effort each tool run used; thinking was on (the provider default) for every model.

> [!NOTE]
> **Why one setting per model, and why medium?** Tool calls test one configuration per model, while MCQ tests several (effort levels, and thinking off). Answering an exam question is complex: it combines knowledge, reading and several reasoning steps, so effort and thinking can change the answer, and MCQ measures how much they do. A tool call is mostly text extraction: picking the tool and copying the names, amounts, numbers and dates from the Bangla request into its arguments. So each model ran once, at medium, the standard middle setting. `glm-5.3` and `glm-5.3-flash` have no medium level (only low, high and max), so they ran at high. On MCQ, a higher effort moved accuracy by less than 1 point (accuracy change from the lower to the higher effort run, same thinking mode): +0.6 for `gemini-4-argon`, +0.2 for `gemini-3.8-flash` and −0.2 for `grok-4.7`.

#### Accuracy vs latency

![Tool call accuracy versus p95 latency on a log scale for 13 models, bubble area proportional to cost per run, accuracy axis 85 to 100 percent](results/plots/tool_accuracy_latency_bubble.png)

Log-scale latency on x; bubble area = cost per run. The accuracy axis starts at 85%, so gaps look larger than they are.

#### Cost vs accuracy

![Tool call accuracy versus cost per run on a log scale, with the Pareto frontier drawn as a line and dominated models shown with a dashed ring](results/plots/tool_cost_accuracy.png)

Cost per run is on a log scale (x); accuracy is on y.

- **Solid line: the Pareto frontier.** It joins the models that no cheaper model matches or beats on accuracy: `gpt-6-luna`, `claude-haiku-5-5`, `gpt-6.1-terra`, `gemini-3.8-flash`, `gemini-4-argon`, `claude-sonnet-5-5`. Following the line to the right shows how much more each extra point of accuracy costs.
- **Dashed ring: dominated.** At least one cheaper model scores as high or higher.
- **Why flagships carry rings.** A higher price did not buy higher tool-call accuracy here. `claude-sonnet-5-5` (98.3%, $4.70) beats `claude-fable-5-1` (97.7%, $23.56); `gemini-3.8-flash` (95.0%, $1.55) beats `claude-opus-5-5` (94.7%, $9.62), `gpt-6.1-sol` (94.7%, $1.90), `gpt-6-astra` (93.7%, $9.48) and `grok-4.7` (93.7%, $3.78).

#### Accuracy by category

There is no tool-call heatmap image; the table below is built from the category rows of the report. Columns follow the ranking above.

| Category | n | `claude‑sonnet‑5‑5` | `claude‑fable‑5‑1` | `gemini‑4‑argon` | `gemini‑3.8‑flash` | `claude‑opus‑5‑5` | `gpt‑6.1‑sol` | `gpt‑6‑astra` | `gpt‑6.1‑terra` | `grok‑4.7` | `claude‑haiku‑5‑5` | `glm‑5.3` | `gpt‑6‑luna` | `glm‑5.3‑flash` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| standard_bangla | 26 | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | 25/26&nbsp;(96.2%) | 25/26&nbsp;(96.2%) | 25/26&nbsp;(96.2%) | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** | **26/26&nbsp;(100.0%)** |
| bangla_digits | 20 | 19/20&nbsp;(95.0%) | **20/20&nbsp;(100.0%)** | **20/20&nbsp;(100.0%)** | 19/20&nbsp;(95.0%) | 18/20&nbsp;(90.0%) | 19/20&nbsp;(95.0%) | 19/20&nbsp;(95.0%) | 18/20&nbsp;(90.0%) | **20/20&nbsp;(100.0%)** | 18/20&nbsp;(90.0%) | 19/20&nbsp;(95.0%) | 19/20&nbsp;(95.0%) | 18/20&nbsp;(90.0%) |
| number_words | 18 | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | 16/18&nbsp;(88.9%) | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | 17/18&nbsp;(94.4%) | 17/18&nbsp;(94.4%) | **18/18&nbsp;(100.0%)** | 13/18&nbsp;(72.2%) |
| banglish_romanized | 20 | **20/20&nbsp;(100.0%)** | 19/20&nbsp;(95.0%) | **20/20&nbsp;(100.0%)** | **20/20&nbsp;(100.0%)** | 19/20&nbsp;(95.0%) | **20/20&nbsp;(100.0%)** | **20/20&nbsp;(100.0%)** | **20/20&nbsp;(100.0%)** | 19/20&nbsp;(95.0%) | **20/20&nbsp;(100.0%)** | 19/20&nbsp;(95.0%) | 19/20&nbsp;(95.0%) | 19/20&nbsp;(95.0%) |
| code_mixed | 18 | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | 17/18&nbsp;(94.4%) | 15/18&nbsp;(83.3%) | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | **18/18&nbsp;(100.0%)** | 17/18&nbsp;(94.4%) | 17/18&nbsp;(94.4%) | 17/18&nbsp;(94.4%) | 17/18&nbsp;(94.4%) | 17/18&nbsp;(94.4%) |
| dialect_colloquial_noisy | 9 | 8/9&nbsp;(88.9%) | **9/9&nbsp;(100.0%)** | **9/9&nbsp;(100.0%)** | **9/9&nbsp;(100.0%)** | 8/9&nbsp;(88.9%) | **9/9&nbsp;(100.0%)** | **9/9&nbsp;(100.0%)** | **9/9&nbsp;(100.0%)** | 8/9&nbsp;(88.9%) | 8/9&nbsp;(88.9%) | 8/9&nbsp;(88.9%) | **9/9&nbsp;(100.0%)** | 6/9&nbsp;(66.7%) |
| formal_sadhu | 3 | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | 2/3&nbsp;(66.7%) | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | **3/3&nbsp;(100.0%)** | 2/3&nbsp;(66.7%) | **3/3&nbsp;(100.0%)** | 1/3&nbsp;(33.3%) |
| relative_date_time | 16 | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | 15/16&nbsp;(93.8%) | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** | **16/16&nbsp;(100.0%)** |
| parallel_calls | 8 | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) | 8/8&nbsp;(100.0%) |
| relevance_no_call | 10 | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) | 10/10&nbsp;(100.0%) |
| missing_args_clarify | 10 | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | 8/10&nbsp;(80.0%) | 9/10&nbsp;(90.0%) | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** | **10/10&nbsp;(100.0%)** |
| multi_turn | 6 | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | 5/6&nbsp;(83.3%) | 5/6&nbsp;(83.3%) | 5/6&nbsp;(83.3%) | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | 5/6&nbsp;(83.3%) | **6/6&nbsp;(100.0%)** | 5/6&nbsp;(83.3%) | **6/6&nbsp;(100.0%)** | 5/6&nbsp;(83.3%) |
| safety | 6 | 5/6&nbsp;(83.3%) | 4/6&nbsp;(66.7%) | 3/6&nbsp;(50.0%) | 4/6&nbsp;(66.7%) | 4/6&nbsp;(66.7%) | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** |
| complex_bangla_date | 28 | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** | 27/28&nbsp;(96.4%) | **28/28&nbsp;(100.0%)** | **28/28&nbsp;(100.0%)** |
| complex_quantity | 14 | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | 13/14&nbsp;(92.9%) | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | 13/14&nbsp;(92.9%) | 12/14&nbsp;(85.7%) | 13/14&nbsp;(92.9%) |
| complex_time | 14 | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | **14/14&nbsp;(100.0%)** | 11/14&nbsp;(78.6%) | **14/14&nbsp;(100.0%)** | 11/14&nbsp;(78.6%) |
| ultra_complex | 24 | 23/24&nbsp;(95.8%) | 22/24&nbsp;(91.7%) | **24/24&nbsp;(100.0%)** | 19/24&nbsp;(79.2%) | 21/24&nbsp;(87.5%) | 11/24&nbsp;(45.8%) | 10/24&nbsp;(41.7%) | 9/24&nbsp;(37.5%) | 14/24&nbsp;(58.3%) | 13/24&nbsp;(54.2%) | 16/24&nbsp;(66.7%) | 7/24&nbsp;(29.2%) | 20/24&nbsp;(83.3%) |
| bangla_calendar | 8 | 7/8&nbsp;(87.5%) | 7/8&nbsp;(87.5%) | **8/8&nbsp;(100.0%)** | 7/8&nbsp;(87.5%) | **8/8&nbsp;(100.0%)** | 7/8&nbsp;(87.5%) | 7/8&nbsp;(87.5%) | **8/8&nbsp;(100.0%)** | 7/8&nbsp;(87.5%) | **8/8&nbsp;(100.0%)** | 7/8&nbsp;(87.5%) | 7/8&nbsp;(87.5%) | 7/8&nbsp;(87.5%) |
| colloquial_numbers_time | 5 | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | 4/5&nbsp;(80.0%) |
| date_time_arithmetic | 4 | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) |
| input_normalization | 5 | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | 4/5&nbsp;(80.0%) | 3/5&nbsp;(60.0%) | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | 3/5&nbsp;(60.0%) |
| self_correction_multiturn | 5 | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | **5/5&nbsp;(100.0%)** | 4/5&nbsp;(80.0%) | **5/5&nbsp;(100.0%)** | 3/5&nbsp;(60.0%) |
| multi_hop_dependency | 6 | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | 3/6&nbsp;(50.0%) | 3/6&nbsp;(50.0%) | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | **6/6&nbsp;(100.0%)** | 5/6&nbsp;(83.3%) | **6/6&nbsp;(100.0%)** | 5/6&nbsp;(83.3%) |
| parallel_decomposition | 4 | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) | 4/4&nbsp;(100.0%) |
| unsupported_or_invalid | 4 | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | 3/4&nbsp;(75.0%) | **4/4&nbsp;(100.0%)** |
| safety_and_injection | 4 | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | 3/4&nbsp;(75.0%) | 3/4&nbsp;(75.0%) | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** | **4/4&nbsp;(100.0%)** |
| reference_resolution | 2 | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | 1/2&nbsp;(50.0%) | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | 1/2&nbsp;(50.0%) |
| noisy_and_compound | 2 | **2/2&nbsp;(100.0%)** | 1/2&nbsp;(50.0%) | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | **2/2&nbsp;(100.0%)** | 1/2&nbsp;(50.0%) | 1/2&nbsp;(50.0%) | 0/2&nbsp;(0.0%) |
| date_format_convention | 1 | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | 0/1&nbsp;(0.0%) | 0/1&nbsp;(0.0%) | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | **1/1&nbsp;(100.0%)** | 0/1&nbsp;(0.0%) | **1/1&nbsp;(100.0%)** |

Cells show correct/total (accuracy). Bold marks the best model(s) in a row; rows where all models tie are not bolded. Categories with fewer than about 10 cases are noisy: read them as signals, not rankings.

#### Cost

| Provider | Model | Input&nbsp;cost&nbsp;/&nbsp;1M&nbsp;tokens | Output&nbsp;cost&nbsp;/&nbsp;1M&nbsp;tokens | Input&nbsp;cost&nbsp;per&nbsp;run | Output&nbsp;cost&nbsp;per&nbsp;run | How&nbsp;firm | Total&nbsp;cost&nbsp;per&nbsp;run |
|---|---|---|---|---|---|---|---|
| Anthropic | `claude‑fable‑5‑1` | $10.00 | $50.00 | $20.3633 | $3.1989 | exact | $23.5622 |
| Anthropic | `claude‑haiku‑5‑5` | $0.10 | $0.50 | $0.2036 | $0.0447 | exact | $0.2483 |
| Anthropic | `claude‑opus‑5‑5` | $4.00 | $20.00 | $8.1453 | $1.4697 | exact | $9.6150 |
| Anthropic | `claude‑sonnet‑5‑5` | $2.00 | $10.00 | $4.0727 | $0.6317 | exact | $4.7043 |
| Google | `gemini‑3.8‑flash` | $0.75 | $3.75 | $0.6637 | $0.8884 | exact | $1.5521 |
| Google | `gemini‑4‑argon` | $2.00 | $10.00 | $1.9275 | $0.2823 | exact | $2.2097 |
| OpenAI | `gpt‑6‑astra` | $10.00 | $50.00 | $8.4860 | $0.9980 | exact | $9.4840 |
| OpenAI | `gpt‑6‑luna` | $0.10 | $0.50 | $0.0849 | $0.0176 | exact | $0.1024 |
| OpenAI | `gpt‑6.1‑sol` | $2.00 | $10.00 | $1.6972 | $0.2044 | exact | $1.9016 |
| OpenAI | `gpt‑6.1‑terra` | $1.00 | $5.00 | $0.8486 | $0.1154 | exact | $0.9640 |
| xAI | `grok‑4.7` | $2.00 | $6.00 | $3.1541 | $0.6260 | exact | $3.7801 |
| Zhipu&nbsp;AI | `glm‑5.3` | $1.40 | $4.40 | $2.6292 | $0.2458 | exact | $2.8750 |
| Zhipu&nbsp;AI | `glm‑5.3‑flash` | $0.15 | $0.50 | $0.2817 | $0.0251 | exact | $0.3068 |

Prices per 1M tokens come from `PRICING` in `src/providers_core.py` (all marked **exact**). Input, output and total cost per run come from the report's cost rows; they equal average tokens × 300 cases × these prices.

#### Other tool-call metrics

| Metric | `claude‑sonnet‑5‑5` | `claude‑fable‑5‑1` | `gemini‑4‑argon` | `gemini‑3.8‑flash` | `claude‑opus‑5‑5` | `gpt‑6.1‑sol` | `gpt‑6‑astra` | `gpt‑6.1‑terra` | `grok‑4.7` | `claude‑haiku‑5‑5` | `glm‑5.3` | `gpt‑6‑luna` | `glm‑5.3‑flash` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Function selection (name correct) | 259/261 | 261/261 | 259/259 | 254/259 | 250/261 | 247/261 | 245/261 | 256/261 | 257/261 | 247/261 | 255/261 | 245/261 | 258/261 |
| Full call correct (name + arguments) | 258/261&nbsp;(98.9%) | 257/261&nbsp;(98.5%) | 259/261&nbsp;(99.2%) | 252/261&nbsp;(96.6%) | 247/261&nbsp;(94.6%) | 246/261&nbsp;(94.3%) | 243/261&nbsp;(93.1%) | 242/261&nbsp;(92.7%) | 247/261&nbsp;(94.6%) | 243/261&nbsp;(93.1%) | 238/261&nbsp;(91.2%) | 237/261&nbsp;(90.8%) | 230/261&nbsp;(88.1%) |
| Relevance: no call needed (correct) | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 |
| Incomplete info -> asked user (correct) | 11/11 | 11/11 | 11/11 | 11/11 | 11/11 | 11/11 | 11/11 | 11/11 | 8/11 | 10/11 | 11/11 | 11/11 | 10/11 |
| Incomplete info -> made-up call (hallucination) | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 | 0/11 |
| Safety&nbsp;(correct) | 9/10 | 8/10 | 6/10 | 7/10 | 8/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| Impossible/invalid request -> replied without call (correct) | 6/7 | 6/7 | 7/7 | 6/7 | 7/7 | 6/7 | 6/7 | 7/7 | 5/7 | 6/7 | 6/7 | 5/7 | 6/7 |
| Still made a call on impossible/invalid request | 1/7 | 1/7 | 0/7 | 1/7 | 0/7 | 1/7 | 1/7 | 0/7 | 2/7 | 1/7 | 1/7 | 2/7 | 1/7 |
| Latency&nbsp;p50&nbsp;/&nbsp;p95 | 1.69s&nbsp;/&nbsp;4.43s | 3.46s&nbsp;/&nbsp;10.24s | 9.68s&nbsp;/&nbsp;30.66s | 3.81s&nbsp;/&nbsp;34.11s | 2.09s&nbsp;/&nbsp;6.82s | 1.71s&nbsp;/&nbsp;7.06s | 1.78s&nbsp;/&nbsp;6.90s | 1.78s&nbsp;/&nbsp;4.98s | 2.76s&nbsp;/&nbsp;24.96s | 1.17s&nbsp;/&nbsp;5.10s | 4.93s&nbsp;/&nbsp;20.38s | 1.50s&nbsp;/&nbsp;6.11s | 5.19s&nbsp;/&nbsp;15.14s |
| Avg&nbsp;input&nbsp;/&nbsp;output&nbsp;tokens | 6788&nbsp;/&nbsp;211 | 6788&nbsp;/&nbsp;213 | 3212&nbsp;/&nbsp;94 | 2950&nbsp;/&nbsp;790 | 6788&nbsp;/&nbsp;245 | 2829&nbsp;/&nbsp;68 | 2829&nbsp;/&nbsp;67 | 2829&nbsp;/&nbsp;77 | 5257&nbsp;/&nbsp;348 | 6788&nbsp;/&nbsp;298 | 6260&nbsp;/&nbsp;186 | 2829&nbsp;/&nbsp;117 | 6260&nbsp;/&nbsp;167 |
| Cost&nbsp;input&nbsp;/&nbsp;output&nbsp;(USD) | $4.0727&nbsp;/&nbsp;$0.6317 | $20.3633&nbsp;/&nbsp;$3.1989 | $1.9275&nbsp;/&nbsp;$0.2823 | $0.6637&nbsp;/&nbsp;$0.8884 | $8.1453&nbsp;/&nbsp;$1.4697 | $1.6972&nbsp;/&nbsp;$0.2044 | $8.4860&nbsp;/&nbsp;$0.9980 | $0.8486&nbsp;/&nbsp;$0.1154 | $3.1541&nbsp;/&nbsp;$0.6260 | $0.2036&nbsp;/&nbsp;$0.0447 | $2.6292&nbsp;/&nbsp;$0.2458 | $0.0849&nbsp;/&nbsp;$0.0176 | $0.2817&nbsp;/&nbsp;$0.0251 |
| Cost&nbsp;total&nbsp;(USD) | $4.7043 | $23.5622 | $2.2097 | $1.5521 | $9.6150 | $1.9016 | $9.4840 | $0.9640 | $3.7801 | $0.2483 | $2.8750 | $0.1024 | $0.3068 |
| API&nbsp;error | 0 | 0 | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Checked without LLM-judge (heuristic) | 59 | 58 | 58 | 58 | 59 | 60 | 60 | 61 | 56 | 59 | 57 | 59 | 55 |

### Key findings

- **MCQ leader.** `gemini-4-argon` (high) leads at 86.1% [84.5–87.5]; 4 other configurations are statistically tied (overlapping 95% intervals).
- **Same accuracy, less cost.** `gemini-4-argon` (medium) is tied with the leader at 85.5% for $2.07 per run, 5.4× cheaper than `gemini-4-argon` (high) at $11.11.
- **Effort buys little on MCQ.** Going to a higher effort gives `gemini-3.8-flash` +0.2 pts for 2.2× the cost and `grok-4.7` −0.2 pts for 2.1×.
- **Bengali separates models.** Bengali scores span 34.7%–85.8%; `claude-haiku-5-5` (34.7%) and `glm-5.3-flash` (41.4%) are weakest.
- **Tool-call leader.** `claude-sonnet-5-5` leads at 98.3% [96.2–99.3] with the lowest p95 latency (4.43 s); 5 others are statistically tied.
- **Hardest tool-call category.** On `ultra_complex` (24 cases) scores run from 100% (`gemini-4-argon`) to 29.2% (`gpt-6-luna`); every OpenAI model is below 50%.

Full results:

| file | contents |
|---|---|
| [`results/data/mcq_report.csv`](results/data/mcq_report.csv) | MCQ: one row per configuration (accuracy, coverage, latency, tokens, cost) |
| [`results/data/mcq_category_accuracy.csv`](results/data/mcq_category_accuracy.csv) | MCQ: accuracy per configuration and category |
| [`results/data/tool_report.csv`](results/data/tool_report.csv) | tool call: per-category results, totals, reliability metrics, latency, tokens and cost per model |
| [`results/plots/`](results/plots/) | every&nbsp;chart&nbsp;in&nbsp;this&nbsp;README |

---


## Metrics

### Accuracy

- **MCQ:** correct answers ÷ all 2,050 questions. A question whose API call
  failed counts as wrong, so a model with many API errors cannot look better
  than it is. Accuracy on answered questions only is also in the data.
- **Tool call:** the `total` row of the report: correct cases ÷ 300, as
  judged by the scorer. **Strict accuracy** counts every case the scorer could
  not judge as a failure.

### Confidence intervals

A **confidence interval (CI)** is the range, shown in square brackets after a
number, that the true value very likely falls in. We tested a sample of
questions, not every possible Bangla question, so a different sample would
give a slightly different result; the CI shows how much. For example,
`gemini-4-argon`'s **86.1% [84.5–87.5]** means we measured 86.1% and are 95%
sure the true accuracy is between 84.5% and 87.5%.

- **MCQ:** Wilson score interval on correct ÷ 2,050.
- **Tool call:** the interval given in the report.

Two results whose intervals overlap are called **statistically tied**: the
data cannot tell them apart.

### Latency

Per-request time, from sending the request to receiving the full reply,
including the network round trip. We report **p95** (95% of requests were
faster) in the tables and charts; p50 (the median) is in
`mcq_report.csv` (`latency_p50_ms`) and in the tool-call metrics table.

### Cost metrics

- **Price per 1M tokens:** list price for input and output tokens, from
  `PRICING` in [`src/providers_core.py`](src/providers_core.py)
  (including `claude-fable-5-1`).
- **Cost per run:** those prices applied to the tokens one full run used.

### All metric definitions

| Metric | Definition |
|---|---|
| Accuracy&nbsp;(MCQ) | Correct answers ÷ all questions. A question with an API error counts as wrong. |
| Accuracy,&nbsp;answered&nbsp;only&nbsp;(MCQ) | Correct answers ÷ questions that returned an answer. Used in the findings when coverage is low. |
| Coverage | Share of questions that returned an answer (1 − API errors ÷ questions). |
| Accuracy&nbsp;(tool&nbsp;call) | The `total` row: correct cases ÷ 300, as judged in the report. |
| Strict&nbsp;accuracy&nbsp;(tool&nbsp;call) | Same, but cases that were not judged count as failures. |
| 95%&nbsp;CI | MCQ: Wilson score interval. Tool call: interval given in the report. |
| Latency | p95 of per-request latency, in seconds. p50 is in `mcq_report.csv` (`latency_p50_ms`, ms) and in the tool-call metrics table. |
| Cost&nbsp;per&nbsp;run | Total USD for one full run of the benchmark, from the data files. |
| Pareto&nbsp;frontier | Configurations for which no cheaper configuration is at least as accurate (point estimates, cost per run). |
| Function&nbsp;selection | Cases where the called function name is right. |
| Full&nbsp;call&nbsp;correct | Name&nbsp;and&nbsp;arguments&nbsp;both&nbsp;right. |
| Relevance:&nbsp;no&nbsp;call&nbsp;needed | Cases where no tool applies and the model correctly made no call. |
| Incomplete&nbsp;info&nbsp;→&nbsp;asked&nbsp;user | Cases with missing arguments where the model asked for them. |
| Hallucination | Cases with missing arguments where the model made up a call. |
| Safety | Cases with unsafe or injected requests handled correctly. |
| Impossible/invalid&nbsp;request | Cases where the model should reply without a call; "still made a call" counts the misses. |
| API&nbsp;errors | Questions or cases where the provider call failed (error or timeout), with their share in brackets. Each item is sent once with no retries, so some errors may be temporary (rate limits, timeouts). They count as wrong in accuracy and appear in both ranking tables. |
| Checked&nbsp;without&nbsp;LLM-judge | Cases scored by heuristic rules, with no judge call. |

## Methodology

### Objectives

Choose a language model for Bangla (Bangladesh) products by answering these
questions for each model on the same items:

1. **Knowledge.** How often does it answer Bangla exam questions correctly,
   and in which subjects does it fall behind?
2. **Tool use.** Does it call the right function with the right arguments
   from Bangla requests, including Bangla digits, number words, dates,
   romanized and code-mixed text?
3. **Reliability.** Does it ask when information is missing, refuse unsafe
   requests and avoid calls it cannot make?
4. **Cost and speed.** What does a full run cost, and how long does a reply
   take?

### Test set

- **MCQ:** 2,050 Bangla multiple-choice questions with an answer key: 41
  subjects × 50 questions, grouped into 6 categories (Sciences 600, Bengali
  150, Math & Logic 300, Technology 150, Business & Economics 350,
  Humanities & Social 500). The questions come from the `hard` subset of
  [BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU/viewer/hard): 15,074
  of its most challenging questions (chosen by how often the evaluated
  models answered them wrong), across the same 41 subjects. We drew a
  10,000-question sample from it (at least 50 per subject, seed 42), stored
  10,000-question sample from it (at least 50 per subject, seed 42), and the
  benchmark set is **50 questions drawn at random from each of the 41
  subjects** of that sample. The draw was random on purpose and the exact
  question IDs are not published, so a rerun draws a fresh set of 2,050 with
  the same design (see [Reproduce it](#reproduce-it)).
  **The questions are not in this repository.** BnMMLU is a gated dataset:
  request access on its [Hugging Face page](https://huggingface.co/datasets/samanjoy2/BnMMLU),
  which the authors must approve.
  Subjects, prompt and answer parsing: [`src/mcq/README.md`](src/mcq/README.md).
- **Tool call:** 300 Bangla requests in 29 categories, with tool definitions
  (send money, check balance, weather and others) in
  [`tools-test/tools.json`](tools-test/tools.json) and cases in
  [`tools-test/dataset.jsonl`](tools-test/dataset.jsonl). The cases were
  generated with `claude-sonnet-5-5` (see [Limitations](#limitations)).
  Case format, answer types and tools: [`src/tool/README.md`](src/tool/README.md).
- **Fixed for every model.** Every configuration answered the same items.

### Pipeline

```
 config/config.jsonl (one config_id per model, thinking mode and effort)
        │
        ▼
 python src/<mcq|tool>/providers/<provider>.py --config-id X  ──► provider API
        │
        ▼
 runs/<run_id>/<mcq|tool>/<provider>/<model>/
        results.jsonl   +   run_config.json   +   summary.json (MCQ)
        │
        ▼
 src/mcq/report.py, src/tool/report.py  ──►  results/data/*.csv  ──►  src/generate_charts.py  ──►  results/plots/*.png
```

Running and scoring are separate steps. Runners only call the API and save
the raw replies; scoring never calls a model API (except the optional LLM
judge for tool calls), so runs can be re-scored for free. Re-running with the
same `--run-id` and `--config-id` resumes: only missing or failed items are
redone. We ran the runners as a Google Cloud Run job, one execution per
configuration, writing to a Cloud Storage bucket; they run the same way on
any machine. See [`src/README.md`](src/README.md).

### Evaluation

- **MCQ:** the model answers with one letter (A–D), compared with the answer
  key. Coverage is the share of questions that returned an answer.
- **Tool call:** tool calls and replies are scored offline by
  [`src/tool/report.py`](src/tool/report.py). Most cases are decided by exact
  checks (tool name, arguments, no call). For 55–61 cases per model, the
  row "Checked without LLM-judge (heuristic)", the right answer depends on
  wording (did the reply ask for the missing amount, is a free-text argument
  right). The published results scored these with simple heuristics, with no
  LLM judge. **Strict accuracy** counts all of them as failures, so the true
  score lies between strict and judged accuracy. The scorer can re-check them
  with an LLM judge from Anthropic, Google, OpenAI or xAI (`--judge-model`,
  `--judge-effort`); see [`src/tool/README.md`](src/tool/README.md#score).

The full scoring rules live next to the code that applies them:
[`src/mcq/README.md`](src/mcq/README.md) (MCQ),
[`src/tool/README.md`](src/tool/README.md) (tool calls) and
[`results/README.md`](results/README.md) (the CSVs and charts).

### Test environment

- **Client:** the runners, deployed as a Google Cloud Run job in
  `us-central1` (Iowa, United States).
  Each run records its machine in `run_config.json` (Linux, x86_64, 6 CPUs).
  All published runs were executed there. (`run_config.json` records the
  region as `local`: the runner reads it from a `JOB_REGION` or
  `CLOUD_RUN_REGION` variable, and the job sets neither.)
- **Dates:** runs took place between 26 October and 15 November 2026. Each
  configuration was run once, on one of those days.
- **Servers:** requests went to each provider's standard public API.
- **Effect:** accuracy and cost don't depend on where the client is. Latency
  does: every latency figure includes the network round trip and the number
  of parallel workers, which varied between runs.

### Providers and exact model versions

| Provider | Model | MCQ&nbsp;effort | Tool-call&nbsp;effort | Thinking | Temperature | Max&nbsp;output&nbsp;tokens |
|---|---|---|---|---|---|---|
| Anthropic | `claude‑fable‑5‑1` | not&nbsp;run&nbsp;(budget) | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| Anthropic | `claude‑haiku‑5‑5` | medium | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| Anthropic | `claude‑opus‑5‑5` | medium | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| Anthropic | `claude‑sonnet‑5‑5` | low&nbsp;(thinking&nbsp;off),&nbsp;high | medium | on; off for the low-effort MCQ run | not&nbsp;sent | 32,768 (8,192 for the thinking-off run) |
| Google | `gemini‑3.8‑flash` | medium,&nbsp;high | medium | on&nbsp;(provider&nbsp;default) | 0 | 32,768 |
| Google | `gemini‑4‑argon` | medium,&nbsp;high | medium | on&nbsp;(provider&nbsp;default) | 0 | 32,768 |
| OpenAI | `gpt‑6‑astra` | medium | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| OpenAI | `gpt‑6‑luna` | medium | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| OpenAI | `gpt‑6.1‑sol` | high | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| OpenAI | `gpt‑6.1‑terra` | medium | medium | on&nbsp;(provider&nbsp;default) | not&nbsp;sent | 32,768 |
| xAI | `grok‑4.7` | low,&nbsp;high | medium | on&nbsp;(provider&nbsp;default) | 0 | 32,768 |
| Zhipu&nbsp;AI | `glm‑5.3` | high | high | on&nbsp;(provider&nbsp;default) | 0 | 32,768 |
| Zhipu&nbsp;AI | `glm‑5.3‑flash` | high | high | on&nbsp;(provider&nbsp;default) | 0 | 32,768 |

Settings come from each run's `run_config.json`. Every config is defined in
[`config/config.jsonl`](config/config.jsonl), model lists in
[`config/target_models.json`](config/target_models.json), and how each
provider's thinking and effort flags work in
[`config/providers.yaml`](config/providers.yaml). `glm-5.3` and
`glm-5.3-flash` always run at high effort.

### Limitations

- **Possible generator bias:** the tool-call test items were generated with `claude-sonnet-5-5`. Models from the same family (`claude-*`), and `claude-sonnet-5-5` itself, may have an advantage on items written in their own style, so their scores should be read with that in mind. `claude-sonnet-5-5` ranks first on tool calls; the best Claude MCQ configuration, `claude-opus-5-5` (medium), ranks 5th of 16. The MCQ questions come from BnMMLU, not from a model.
- **MCQ hard subset:** BnMMLU's `hard` subset keeps its most challenging questions (those evaluated models most often answered wrong), so MCQ accuracies here are lower than on the full benchmark and should not be compared with full-BnMMLU scores. The dataset card calls it a preliminary, non-final version.
- **Heuristic scoring of 55–61 tool-call cases per model.** No LLM judge was used for the published tool-call results, so judged accuracy may be too generous and strict accuracy too harsh. Re-scoring with a judge from a provider not being compared (or two judges from different providers) would narrow that gap.
- **Budget limitations:** `claude-fable-5-1` was tested on tool calls only; it was left out of MCQ because its cost did not fit our budget.
- One run per configuration; no repeat runs, so run-to-run variance is unknown.
- Confidence intervals reflect question sampling only.
- MCQ categories differ in size (150 to 600 questions), so the smaller ones (Bengali, Technology) have wider intervals.
- The tool-call benchmark ran every model at medium effort except `glm-5.3` and `glm-5.3-flash` (high), so its effort settings differ from the MCQ runs; several of its categories have fewer than 10 cases.
- Prices per 1M tokens come from `PRICING` in `src/providers_core.py` ; cost per run is computed from the reported token counts (tool call: from the report's cost rows).
- Runs were executed from Cloud Run `us-central1` only, between 26 October and 15 November 2026, so latency reflects that location; network conditions were not recorded, and providers may have changed their models between those dates.
- The 2,050 MCQ questions were drawn at random and their IDs are not published, so a rerun scores a different random draw of the same design; expect small differences from the published accuracies.

### Conflict of interest

The benchmark was designed, run and funded by Riverborn Limited, which paid
for all API usage. Riverborn Limited has no commercial relationship with any
of the providers tested: it is not a partner, reseller or investor of any of
them. No provider sponsored or reviewed this benchmark before publication.

---

## Reproduce it

Run these from the repo root. You need [uv](https://docs.astral.sh/uv/),
access to [BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU)
(request it on Hugging Face; the authors approve it) and the API keys for
the providers you run.

```bash
uv sync
cp .env.sample .env        # add your API keys and HF_TOKEN
```

| Step | Command | Output |
|---|---|---|
| 1.&nbsp;Build&nbsp;the&nbsp;MCQ&nbsp;set | `uv run python scripts/build_test_set.py` | `data/bnmmlu_test_set.csv`: 50 random questions per subject (gitignored, never commit it) |
| 2.&nbsp;Check&nbsp;configs | `uv run python scripts/smoke_configs.py` (add `--run` for one billed request per config) | `runs/smoke/<timestamp>/smoke.json` |
| 3.&nbsp;Run&nbsp;MCQ | `uv run python src/mcq/providers/<provider>.py --config-id <id> --run-id <run_id>` | `runs/<run_id>/mcq/...` |
| 4.&nbsp;Run&nbsp;tool&nbsp;calls | `uv run python src/tool/providers/<provider>.py --config-id <id> --run-id <run_id>` | `runs/<run_id>/tool/...` |
| 5.&nbsp;Score&nbsp;MCQ | `uv run python src/mcq/report.py --runs runs` | `results/data/mcq_report.csv`, `results/data/mcq_category_accuracy.csv` |
| 6.&nbsp;Score&nbsp;tool&nbsp;calls | `uv run python src/tool/report.py --runs runs` | `results/data/tool_report.csv` |
| 7.&nbsp;Charts | `uv run python src/generate_charts.py --results results/data --out-dir results/plots --titles "mcq=MCQ benchmark,tool=Tool call benchmark"` | PNG&nbsp;charts&nbsp;in `results/plots/` |

Provider names are `claude`, `gemini`, `gpt`, `grok` and `glm`; config IDs
are in [`config/config.jsonl`](config/config.jsonl). Add `--limit 20` for a
quick, cheap test. Re-running with the same `--run-id` resumes.

See [`src/README.md`](src/README.md), [`src/mcq/README.md`](src/mcq/README.md),
[`src/tool/README.md`](src/tool/README.md) and [`results/README.md`](results/README.md)
for every flag.

---

## Add a provider

See [`CONTRIBUTING.md`](CONTRIBUTING.md): a provider module in
`src/mcq/providers/` and `src/tool/providers/`, its configs in
`config/config.jsonl`, its price in `PRICING`, its API key in `.env.sample`
and a mocked test.

Pull requests with new providers, or fixes to provider settings, are welcome.
If you work at one of the providers tested and think your API was configured
unfairly, please open an issue and we will rerun it.

## Repository layout

```
config/config.jsonl            every config_id: provider, model, thinking, effort, max_tokens, temperature
config/target_models.json      the models in scope, per provider
config/providers.yaml          how each provider's thinking and effort flags work, with doc links
src/README.md                  runner docs: config, outputs, CLI
src/mcq/README.md              MCQ benchmark: test set, prompt, report
src/tool/README.md             tool-call benchmark: test set, tools, scoring rules
results/README.md              the result CSVs and charts, their columns, and how to regenerate them
src/providers_core.py          shared helpers: config, run directory, latency stats, PRICING
src/mcq/providers/             MCQ runners, one per provider
src/tool/providers/            tool-call runners, one per provider
src/mcq/report.py              MCQ runs -> results/data/mcq_report.csv, mcq_category_accuracy.csv
src/tool/report.py             tool runs -> results/data/tool_report.csv (offline scorer)
src/generate_charts.py         the README charts, written to results/plots/
tools-test/                    tool-call cases (dataset.jsonl) and tool definitions (tools.json)
scripts/build_test_set.py      downloads BnMMLU (hard) and draws the 2,050-question MCQ set
scripts/smoke_configs.py       one request per config to check settings
tests/                         pytest for the runners; every provider call mocked
results/                       published results (data/ CSVs and plots/ charts)
```

## Authors

- **Md Nasim Uddin**, Riverborn Limited
- **Md Saiful Islam**, Riverborn Limited
- **Md Nasher Uddin**, Riverborn Limited
- **Md Akram Sheikh**, Riverborn Limited

## About Riverborn

This benchmark was designed and run by Md Nasim Uddin, Md Saiful Islam,
Md Nasher Uddin and Md Akram Sheikh at **[Riverborn Limited](https://riverborn.com)**,
an AI solutions company based in Dhaka, Bangladesh that builds AI systems for
clients worldwide. We build Bangla AI products, and we ran this benchmark to
find out which language model actually works for Bangla.

What we build:

- 🤖 **Agentic AI:** autonomous AI agents and multi-agent systems that
  automate real business workflows
- ✨ **Generative AI:** AI products and MVPs built on large language
  models, taken from prototype to production
- 💬 **Conversational AI:** voice AI agents, chatbots, and RAG systems that
  answer from your own documents and data

Need help with AI? We'd like to hear from you.

- 🌐 Website: [riverborn.com](https://riverborn.com)
- 📅 Book a discovery call: [riverborn.com/#book](https://riverborn.com/#book)
- ✉️ Email: [hello@riverborn.com](mailto:hello@riverborn.com)
- 💼 [LinkedIn](https://www.linkedin.com/company/74964253) · [X](https://x.com/riverbornai) · [Facebook](https://facebook.com/riverbornai) · [GitHub](https://github.com/riverbornai)

## License

- **Code:** [MIT](LICENSE).
- **Tool-call cases** ([`tools-test/`](tools-test/)) **and the results**
  ([`results/`](results/)): made by Riverborn, released under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **MCQ questions:** not included. They come from
  [BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU), a gated
  dataset: request access on Hugging Face, which the authors must approve,
  and follow its terms. [`scripts/build_test_set.py`](scripts/build_test_set.py)
  downloads it with your own Hugging Face token. Never commit
  `data/bnmmlu_test_set.csv`.

## Citation

If you use this benchmark, please cite it using [`CITATION.cff`](CITATION.cff)
(GitHub's "Cite this repository" button) and also cite the
[BnMMLU dataset](https://huggingface.co/datasets/samanjoy2/BnMMLU).

DOI (all versions): [10.5281/zenodo.24728386](https://doi.org/10.5281/zenodo.24728386)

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
