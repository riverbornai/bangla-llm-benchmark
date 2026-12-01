# MCQ benchmark

Bangla multiple-choice exam questions: the model gets a question and four
options and answers with one letter (A, B, C or D), which is compared with the
answer key. This folder holds the MCQ runners and the report that turns their
runs into the CSVs in `results/data/`.

For the benchmark's results, see the [main README](../../README.md#mcq-benchmark).
For running the runners (configs, CLI), see
[`../README.md`](../README.md). For the CSVs and charts, see
[`../../results/README.md`](../../results/README.md).

| File | What&nbsp;it's&nbsp;for |
|---|---|
| [`providers/claude.py`](providers/claude.py), [`gemini.py`](providers/gemini.py), [`gpt.py`](providers/gpt.py), [`grok.py`](providers/grok.py), [`glm.py`](providers/glm.py) | One&nbsp;runner&nbsp;per&nbsp;provider. |
| [`providers/common.py`](providers/common.py) | Shared CLI, prompt, answer parsing and run loop. |
| [`providers/openai_compat.py`](providers/openai_compat.py) | Shared Responses-API client used by the OpenAI and xAI runners. |
| [`mcq_data.py`](mcq_data.py) | Loads the dataset CSV and parses answer letters. |
| [`report.py`](report.py) | Reads every run's `summary.json` and writes the MCQ CSVs. |
| [`score.py`](score.py) | Stand-alone scorer for flat `runs/mcq/*.jsonl` files (the earlier run format); `report.py` is used for the published results. |

## Test set

The questions come from the `hard` subset of
[BnMMLU](https://huggingface.co/datasets/samanjoy2/BnMMLU/viewer/hard):
15,074 of its most challenging questions (chosen by how often the evaluated
models answered them wrong), in 41 subjects. Every published run answered
the same **2,050 questions: 41 subjects × 50 questions**, drawn at random.

**BnMMLU is gated and is not redistributed here.** Request access on its
[Hugging Face page](https://huggingface.co/datasets/samanjoy2/BnMMLU); the
authors must approve it. Then
[`../../scripts/build_test_set.py`](../../scripts/build_test_set.py) downloads
the hard subset with your `HF_TOKEN` and writes `data/bnmmlu_test_set.csv`
(gitignored). Columns: `Unique_Serial`, `subject_name`, `question`,
`correct_answer` (a–d), `options` (four choices).

[`report.py`](report.py) groups the 41 subjects into 6 categories:

| Category | Subjects | Questions | Subject&nbsp;names |
|---|---|---|---|
| Sciences | 12 | 600 | Agricultural Sciences, Cell Biology & Genetics, Conceptual Physics (basic laws), Ecology & Environmental Biology, General Science, Human Biology & Anatomy, Inorganic Chemistry, Mechanics, Organic Chemistry, Physical & Analytical Chemistry, Relativity & Modern Physics, Thermodynamics & Electromagnetism |
| Bengali | 3 | 150 | Bengali Language & Syntax, Bengali Literature, Bengali Poetry |
| Math&nbsp;&&nbsp;Logic | 6 | 300 | Algebra & Number Theory, Calculus & Analysis, Elementary Mathematics, Statistics: Probability & Inference, Formal Logic, Critical Thinking |
| Technology | 3 | 150 | AI & Data Science Basics, Networking & Security, Programming & Algorithms |
| Business&nbsp;&&nbsp;Economics | 7 | 350 | Banking & Investment, Business Strategy & Management, Corporate Finance, Economics, Entrepreneurship, Financial Accounting, Production & Operations |
| Humanities&nbsp;&&nbsp;Social | 10 | 500 | Behavioral Psychology, Cognitive Psychology, Civics & Governance, Comparative Religion, Geography, Global Facts & Current Affairs, History & Culture (Bangladesh/World basics), Miscellaneous GK (sports, arts, pop culture), Moral & Ethical Studies, Social Work & Welfare |

A subject not in this list is reported under "Other", with a warning.

How the 2,050 were drawn, in two steps, both in `build_test_set.py`:

1. A 10,000-question sample of the hard subset: at least 50 questions per
   subject, the rest in proportion to subject size, seed 42 (the logic of
   [`../../scripts/sample_10k.py`](../../scripts/sample_10k.py)).
2. 50 questions at random from each of the 41 subjects of that sample.

Step 2 was random on purpose, and the question IDs we used are not published,
so a rebuild gives a different 2,050 questions with the same design. Pass
`--seed` to make your own draw repeatable.

## How a question is asked

Every provider gets the same system prompt and question format (from
[`providers/common.py`](providers/common.py)):

```
system: You are taking a multiple-choice exam. Reply with only one letter: A, B, C or D. No explanation.

নিচের বহুনির্বাচনী প্রশ্নটির সঠিক উত্তর বেছে নাও।
Answer with only the letter (A, B, C or D).

প্রশ্ন: <question>
A. <option 1>
B. <option 2>
C. <option 3>
D. <option 4>
উত্তর:
```

The answer is read as JSON `{"answer": "A"}` when the reply is JSON;
otherwise the first standalone A–D (or Bangla ক–ঘ) in the reply is taken. A
reply with no letter, or an API error, counts as wrong.

## Run

```bash
python src/mcq/providers/gemini.py --config-id gemini-4-argon-thinking-default-on-effort-high --limit 20
python src/mcq/providers/claude.py --config-id claude-sonnet-5-5-thinking-off-effort-low --shuffle --seed 0 --limit 200
```

`--shuffle --seed N` picks a random but repeatable subset. All other flags
are in [`../README.md`](../README.md#cli).

Each run writes `results.jsonl`, `run_config.json`, `summary.json` and
`confusion_matrix.csv` (gold letter against predicted letter, which shows if a
model favours one letter).

## Report

```bash
python src/mcq/report.py --runs <runs-dir> --out-dir results/data
```

It reads `<runs-dir>/<run_id>/mcq/<provider>/<model>/summary.json` for every
run and writes two CSVs to `--out-dir` (default `results/data/`):

| File | One&nbsp;row&nbsp;per | Columns |
|---|---|---|
| [`mcq_report.csv`](../../results/data/mcq_report.csv) | configuration | `config_id`, `questions`, `api_errors`, `coverage`, `accuracy_answered_only`, `accuracy_all_questions`, `latency_p50_ms`, `latency_p90_s`, `latency_p95_s`, `input_tokens`, `output_tokens`, `cost_usd` |
| [`mcq_category_accuracy.csv`](../../results/data/mcq_category_accuracy.csv) | configuration | `config_id`, then accuracy for each of the 6 categories |

**Accuracy** is correct ÷ all questions, so an API error counts as wrong;
accuracy on answered questions is kept alongside it. **Cost** is the run's
total input and output tokens times the prices in `PRICING`
([`../providers_core.py`](../providers_core.py)).

Charts are drawn from these CSVs by
[`../generate_charts.py`](../generate_charts.py); see
[`../../results/README.md`](../../results/README.md).
