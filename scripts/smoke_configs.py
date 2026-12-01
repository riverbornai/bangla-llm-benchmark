#!/usr/bin/env python3
"""Smoke test: ONE real MCQ request per config, to find combinations an API rejects before a full run.

  python scripts/smoke_configs.py                         # dry run: list what would be called, no network
  python scripts/smoke_configs.py --run                   # send one request per config (billed)
  python scripts/smoke_configs.py --run --providers openai --models gpt-6.1-sol

Z.ai is excluded by default (add it with --providers ... zai). Configs run one after another, each
request timed once with no retries. A provider whose key is not set is skipped, not failed. Results are
written once to runs/smoke/<timestamp>/smoke.json; error text is status/request id/short message only.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "mcq" / "providers"))
import claude  # noqa: E402  (mcq)
import gemini  # noqa: E402
import gpt  # noqa: E402
import grok  # noqa: E402
from common import describe_error, load_bnmmlu, read_answer  # noqa: E402

DEFAULT_PROVIDERS = ["google", "anthropic", "openai", "xai"]
FACTORIES = {
    "google": gemini.GeminiProvider,
    "anthropic": claude.ClaudeProvider,
    "openai": gpt.GPTProvider,
    "xai": grok.GrokProvider,
}
KEY_ENVS = {
    "google": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
    "anthropic": ["ANTHROPIC_API_KEY"],
    "openai": ["OPENAI_API_KEY"],
    "xai": ["XAI_API_KEY"],
}


def select_configs(
    path: Path, providers: list[str], models: Optional[list[str]]
) -> list[dict[str, Any]]:
    """Configs of the chosen providers (and models), in file order."""
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return [
        r
        for r in rows
        if r["provider"] in providers and (not models or r["model"] in models)
    ]


def smoke_one(
    cfg: dict[str, Any], question: dict[str, Any], timeout: float
) -> dict[str, Any]:
    """One request for one config; never raises."""
    res: dict[str, Any] = {
        "config_id": cfg["config_id"],
        "provider": cfg["provider"],
        "model": cfg["model"],
    }
    try:
        provider = FACTORIES[cfg["provider"]](cfg, timeout)
        out = provider(question)
        res.update(
            status="ok",
            pred=read_answer(out["text"]),
            gold=question["answer"],
            total_ms=out["total_ms"],
            input_tokens=out["input_tokens"],
            output_tokens=out["output_tokens"],
            stop_reason=out["stop_reason"],
            temperature=cfg.get("temperature"),
        )
    except Exception as e:  # noqa: BLE001
        res.update(status="error", error=describe_error(e))
    return res


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--run", action="store_true", help="actually send requests (default: dry run)"
    )
    ap.add_argument(
        "--providers", nargs="+", default=DEFAULT_PROVIDERS, choices=[*FACTORIES, "zai"]
    )
    ap.add_argument("--models", nargs="+", help="only these model ids")
    ap.add_argument("--config", default=str(ROOT / "config/config.jsonl"))
    ap.add_argument("--data", default=str(ROOT / "data/bnmmlu_test_set.csv"))
    ap.add_argument(
        "--row", type=int, default=0, help="which dataset row to send (default: first)"
    )
    ap.add_argument("--timeout", type=float, default=60 * 10)
    ap.add_argument("--out-dir", default=str(ROOT / "runs/smoke"))
    args = ap.parse_args(argv)

    if "zai" in args.providers:
        sys.exit(
            "Z.ai has no smoke factory here; run src/mcq/providers/glm.py with --limit 1 instead"
        )
    configs = select_configs(Path(args.config), args.providers, args.models)
    print(
        f"{len(configs)} configs: "
        + ", ".join(
            f"{p}={sum(c['provider'] == p for c in configs)}" for p in args.providers
        )
    )
    if not args.run:
        for c in configs:
            print(
                f"  would call {c['config_id']}  (max_tokens={c['max_tokens']}, temperature={c['temperature']})"
            )
        print("dry run only; add --run to send one real request per config")
        return 0

    question = load_bnmmlu(args.data)[args.row]
    results: list[dict[str, Any]] = []
    for c in configs:
        if not any(os.environ.get(k) for k in KEY_ENVS[c["provider"]]):
            r = {
                "config_id": c["config_id"],
                "provider": c["provider"],
                "model": c["model"],
                "status": "skipped",
                "error": f"none of {KEY_ENVS[c['provider']]} is set",
            }
        else:
            r = smoke_one(c, question, args.timeout)
        results.append(r)
        extra = (
            f"{r['total_ms']:.0f} ms, {r['output_tokens']} out"
            if r["status"] == "ok"
            else r["error"]
        )
        print(f"  [{r['status']:7}] {r['config_id']}  {extra}", flush=True)

    out = Path(args.out_dir) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True, exist_ok=True)
    (out / "smoke.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    bad = [r for r in results if r["status"] == "error"]
    print(
        f"ok={sum(r['status'] == 'ok' for r in results)} error={len(bad)} "
        f"skipped={sum(r['status'] == 'skipped' for r in results)} -> {out / 'smoke.json'}"
    )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
