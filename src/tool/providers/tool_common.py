"""Shared harness for tool (function-calling) providers: run loop, resume and latency summary."""

import argparse
import concurrent.futures as cf
import json
import sys
from pathlib import Path
from typing import Any, Callable, Optional

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # for providers_core
from providers_core import (  # noqa: E402,F401  (re-exported for providers and tests)
    ResultsFile,
    default_config_path,
    default_runs_dir,
    describe_error,
    latency_stats,
    load_config,
    percentile,
    prepare_run_dir,
    write_run_config,
)

load_dotenv()  # API keys from .env

Provider = Callable[[dict[str, Any]], dict[str, Any]]


def load_jsonl(path: Any) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_summary(
    out_dir: Path, cfg: dict[str, Any], recs: list[dict[str, Any]]
) -> dict[str, Any]:
    """p50/p90/p95/mean of total_ms overall and per category, plus token totals."""
    ok = [r for r in recs if not r.get("error")]
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for r in ok:
        by_cat.setdefault(r["category"], []).append(r)
    summary = {
        "config_id": cfg["config_id"],
        "model": cfg["model"],
        "n": len(recs),
        "errors": len(recs) - len(ok),
        "no_tool_call_rows": sum(1 for r in ok if not r["calls"]),
        "latency": latency_stats([r["total_ms"] for r in ok]),
        "latency_by_category": {
            c: latency_stats([r["total_ms"] for r in rs])
            for c, rs in sorted(by_cat.items())
        },
        "total_input_tokens": sum(r["input_tokens"] for r in ok),
        "total_output_tokens": sum(r["output_tokens"] for r in ok),
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def run(
    args: Any,
    factory: Callable[[dict[str, Any], dict[str, Any], float], Provider],
    provider: Optional[Provider] = None,
) -> dict[str, Any]:
    """Run one config over the test cases; `factory(cfg, meta, timeout)` builds the provider."""
    cfg = load_config(args.config, args.config_id)
    run_id, out_dir = prepare_run_dir(args.runs_dir, args.run_id, "tool", cfg)
    results_path = out_dir / "results.jsonl"

    meta = json.load(open(args.tools, encoding="utf-8"))  # system_prompt + tools
    cases = load_jsonl(args.testset)
    if args.categories:
        cases = [c for c in cases if c["category"] in args.categories.split(",")]
    if args.limit:
        cases = cases[: args.limit]

    provider = provider or factory(cfg, meta, args.timeout)
    write_run_config(
        out_dir,
        run_id,
        cfg,
        getattr(provider, "sent_flags", None),
        testset=args.testset,
        tools=args.tools,
        limit=args.limit,
        workers=args.workers,
    )

    results = ResultsFile(results_path, "id")
    done = results.done()
    todo = [c for c in cases if c["id"] not in done]
    print(
        f"{len(cases)} cases, {len(done)} done, running {len(todo)} -> {out_dir}",
        flush=True,
    )

    done_n = {"n": 0}

    def work(case: dict[str, Any]) -> dict[str, Any]:
        rec = {
            "id": case["id"],
            "category": case["category"],
            "model": cfg["model"],
            "config_id": cfg["config_id"],
        }
        try:
            r = provider(case)  # one request, timed once, no retries
            rec.update(
                r, latency_s=r["total_ms"] / 1000, error=None
            )  # latency_s: bangla_fc_report.py
        except Exception as e:  # noqa: BLE001
            rec.update(
                text="",
                calls=[],
                total_ms=None,
                latency_s=None,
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

    wanted = {c["id"] for c in cases}
    final = [r for k, r in results.recs.items() if k in wanted]
    summary = write_summary(out_dir, cfg, final)
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "n",
                    "errors",
                    "no_tool_call_rows",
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
    factory: Callable[[dict[str, Any], dict[str, Any], float], Provider],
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
    ap.add_argument("--testset", default="tools-test/dataset.jsonl")
    ap.add_argument("--tools", default="tools-test/tools.json")
    ap.add_argument("--categories", help="comma-separated category names")
    ap.add_argument(
        "--run-id",
        help="default: UTC timestamp + config_id; reuse the same id to resume",
    )
    ap.add_argument("--runs-dir", default=default_runs_dir())
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=60 * 10)
    run(ap.parse_args(argv), factory)
