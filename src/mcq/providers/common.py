"""Shared MCQ provider harness: config, run loop, latency summary and confusion matrix."""

import argparse
import concurrent.futures as cf
import csv
import json
import os
import random
import sys
from pathlib import Path
from typing import Any, Callable, Optional

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # for mcq_data
from mcq_data import LETTERS, load_bnmmlu, parse_letter  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # for providers_core
from providers_core import (  # noqa: E402,F401  (re-exported for providers and tests)
    ResultsFile,
    default_config_path,
    default_mcq_data,
    default_runs_dir,
    describe_error,
    latency_stats,
    load_config,
    percentile,
    prepare_run_dir,
    safe_name,
    write_run_config,
)

load_dotenv()  # API keys from .env

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string", "enum": list(LETTERS)}},
    "required": ["answer"],
}
SYSTEM = "You are taking a multiple-choice exam. Reply with only one letter: A, B, C or D. No explanation."
PROMPT = (
    "নিচের বহুনির্বাচনী প্রশ্নটির সঠিক উত্তর বেছে নাও।\n"
    "Answer with only the letter (A, B, C or D).\n\n"
    "প্রশ্ন: {question}\n"
    "A. {A}\nB. {B}\nC. {C}\nD. {D}\n"
    "উত্তর:"
)


Provider = Callable[[dict[str, Any]], dict[str, Any]]


def build_prompt(q: dict[str, Any]) -> str:
    return PROMPT.format(question=q["question"], **dict(zip(LETTERS, q["choices"])))


def read_answer(text: str) -> Optional[str]:
    try:
        v = json.loads(text).get("answer")
        if v in LETTERS:
            return v
    except (ValueError, AttributeError):
        pass
    return parse_letter(text)


# ---------------------------------------------------------------------- summary
def confusion_matrix(
    recs: list[dict[str, Any]],
) -> tuple[list[str], dict[str, dict[str, int]]]:
    cols = [*LETTERS, "none"]
    m = {g: {p: 0 for p in cols} for g in LETTERS}
    for r in recs:
        m[r["gold"]][r["pred"] or "none"] += 1
    return cols, m


def write_outputs(
    out_dir: Path, cfg: dict[str, Any], recs: list[dict[str, Any]]
) -> dict[str, Any]:
    ok = [r for r in recs if not r.get("error")]
    cols, m = confusion_matrix(recs)
    with open(out_dir / "confusion_matrix.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gold\\pred", *cols])
        for g in LETTERS:
            w.writerow([g, *(m[g][c] for c in cols)])
    by_subject = {}
    for r in ok:
        by_subject.setdefault(r["subject_name"], []).append(r)
    correct = sum(r["pred"] == r["gold"] for r in recs)
    summary = {
        "config_id": cfg["config_id"],
        "model": cfg["model"],
        "n": len(recs),
        "errors": len(recs) - len(ok),
        "correct": correct,
        "accuracy": correct / len(recs) if recs else None,
        "latency": latency_stats([r["total_ms"] for r in ok]),
        "latency_by_subject": {
            s: latency_stats([r["total_ms"] for r in rs])
            for s, rs in sorted(by_subject.items())
        },
        "accuracy_by_subject": {
            s: sum(r["pred"] == r["gold"] for r in rs) / len(rs)
            for s, rs in sorted(by_subject.items())
        },
        "total_input_tokens": sum(r["input_tokens"] for r in ok),
        "total_output_tokens": sum(r["output_tokens"] for r in ok),
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


# --------------------------------------------------------------------------- run
def run(
    args: Any,
    factory: Callable[[dict[str, Any], float], Provider],
    provider: Optional[Provider] = None,
) -> dict[str, Any]:
    """Run one config over the dataset; `factory(cfg, timeout)` builds the provider."""
    cfg = load_config(args.config, args.config_id)
    if not os.path.exists(
        args.data
    ):  # fail before creating run dirs or building clients
        raise SystemExit(
            f"dataset not found: {args.data} (DATASET_PATH={os.environ.get('DATASET_PATH')!r}). "
            "Check the object path inside the dataset bucket, or pass --data <path>."
        )
    run_id, out_dir = prepare_run_dir(args.runs_dir, args.run_id, "mcq", cfg)
    results_path = out_dir / "results.jsonl"

    provider = provider or factory(cfg, args.timeout)
    questions = load_bnmmlu(args.data)
    if args.shuffle:
        random.Random(args.seed).shuffle(questions)
    if args.limit:
        questions = questions[: args.limit]

    write_run_config(
        out_dir,
        run_id,
        cfg,
        getattr(provider, "sent_flags", None),  # null = flag not supported/not sent
        data=args.data,
        limit=args.limit,
        workers=args.workers,
    )

    results = ResultsFile(results_path, "Unique_Serial")
    done = results.done()
    todo = [q for q in questions if q["id"] not in done]
    print(
        f"{len(questions)} questions, {len(done)} done, running {len(todo)} -> {out_dir}",
        flush=True,
    )

    done_n = {"n": 0}

    def work(q: dict[str, Any]) -> dict[str, Any]:
        rec = {
            "Unique_Serial": q["id"],
            "subject_name": q["subject_name"],
            "model": cfg["model"],
            "config_id": cfg["config_id"],
            "gold": q["answer"],
        }
        try:
            r = provider(q)
            rec.update(r, pred=read_answer(r["text"]), error=None)
        except Exception as e:  # noqa: BLE001  one request per item, no retries
            rec.update(
                text="",
                pred=None,
                total_ms=None,
                input_tokens=0,
                output_tokens=0,
                stop_reason=None,
                error=describe_error(e),
            )
        done_n["n"] += 1
        if results.add(rec):  # progress heartbeat per checkpoint batch
            print(
                f"  {done_n['n']}/{len(todo)} done (results.jsonl checkpointed)",
                flush=True,
            )
        return rec

    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(work, todo))
    results.flush()

    final = results.recs  # last record per id wins
    wanted = {q["id"] for q in questions}
    summary = write_outputs(out_dir, cfg, [r for k, r in final.items() if k in wanted])
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "n",
                    "errors",
                    "accuracy",
                    "latency",
                    "total_input_tokens",
                    "total_output_tokens",
                )
            },
            indent=2,
        )
    )
    return summary


def main(
    factory: Callable[[dict[str, Any], float], Provider],
    doc: str = "",
    argv: Optional[list[str]] = None,
) -> None:
    ap = argparse.ArgumentParser(
        description=doc, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--config-id", required=True, help="config_id from config/config.jsonl"
    )
    ap.add_argument("--config", default=default_config_path())
    ap.add_argument("--data", default=default_mcq_data())
    ap.add_argument(
        "--run-id", help="default: UTC timestamp; reuse the same id to resume"
    )
    ap.add_argument("--runs-dir", default=default_runs_dir())
    ap.add_argument("--limit", type=int)
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=60 * 10)
    run(ap.parse_args(argv), factory)
