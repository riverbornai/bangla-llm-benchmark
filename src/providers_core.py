"""Helpers shared by every benchmark type (mcq, tool): config, run directory, context, latency stats."""

import json
import os
import threading
import platform
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

PRICING = {
    # OpenAI
    "gpt-6-astra": (10.00, 50.00),
    "gpt-6.1-sol": (2.00, 10.00),
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-6-luna": (0.10, 0.50),
    # Zhipu AI (GLM)
    "glm-5.3": (1.40, 4.40),
    "glm-5.3-flash": (0.15, 0.50),
    # xAI
    "grok-4.7": (2.00, 6.00),
    # Google
    "gemini-4-argon": (2.00, 10.00),
    "gemini-3.8-flash": (0.75, 3.75),
    # Anthropic
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-1": (10, 50),
}


def default_config_path() -> str:
    """config.jsonl location: PROVIDER_CONFIG_PATH on the Cloud Run job, else the repo copy."""
    return os.environ.get("PROVIDER_CONFIG_PATH") or "config/config.jsonl"


def default_runs_dir() -> str:
    """Run output root: <OUTPUT_ROOT>/runs on the job (GCS FUSE mount), else ./runs."""
    root = os.environ.get("OUTPUT_ROOT")
    return str(Path(root) / "runs") if root else "runs"


def default_mcq_data() -> str:
    """MCQ csv: DATASET_PATH (a directory, or the csv itself) on the job, else data/."""
    base = os.environ.get("DATASET_PATH")
    if not base:
        return "data/bnmmlu_test_set.csv"
    return base if base.endswith(".csv") else str(Path(base) / "bnmmlu_test_set.csv")


def describe_error(e: Exception) -> str:
    """Safe error text: type, status code, request id and a short provider message.

    Never includes headers or the response body (security.md: no full provider responses in logs).
    """
    parts = [type(e).__name__]
    status = getattr(e, "status_code", None)
    if status is not None:
        parts.append(f"status={status}")
    request_id = getattr(e, "request_id", None) or getattr(
        getattr(e, "response", None), "headers", {}
    ).get("x-request-id")
    if request_id:
        parts.append(f"request_id={request_id}")
    body = getattr(e, "body", None)
    if isinstance(body, dict):
        body = body.get("message") or body.get("error") or body
        if isinstance(body, dict):
            body = body.get("message")
    msg = body if isinstance(body, str) else str(e).split(" - ")[0]
    if msg:
        parts.append(f"message={str(msg)[:300]}")
    return " ".join(parts)


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s)


def load_config(path: Any, config_id: str) -> dict[str, Any]:
    """Return the config object with this config_id from a JSON-lines file."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                c = json.loads(line)
                if c["config_id"] == config_id:
                    return c
    raise SystemExit(f"config_id {config_id!r} not found in {path}")


def percentile(values: list[float], p: int) -> Optional[float]:
    """Nearest-rank percentile."""
    if not values:
        return None
    s = sorted(values)
    return s[max(0, min(len(s) - 1, -(-p * len(s) // 100) - 1))]


def latency_stats(ms: list[float]) -> dict[str, Any]:
    return {
        "n": len(ms),
        "mean_ms": statistics.fmean(ms) if ms else None,
        "p50_ms": percentile(ms, 50),
        "p90_ms": percentile(ms, 90),
        "p95_ms": percentile(ms, 95),
    }


def run_context() -> dict[str, Any]:
    """Job region and machine: network distance to the provider is part of latency."""
    return {
        "region": os.environ.get(
            "JOB_REGION", os.environ.get("CLOUD_RUN_REGION", "local")
        ),
        "machine": platform.machine(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "memory": os.environ.get("JOB_MEMORY", "unknown"),
    }


def prepare_run_dir(
    runs_dir: str, run_id: Optional[str], type_name: str, cfg: dict[str, Any]
) -> tuple[str, Path]:
    """Create runs/<type>/<run_id>/<provider>/<model>/; refuse a dir already used by another config."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = run_id or f"{stamp}-{cfg['config_id']}"
    out_dir = (
        Path(runs_dir) / type_name / run_id / cfg["provider"] / safe_name(cfg["model"])
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    rc_path = out_dir / "run_config.json"
    if rc_path.exists():  # one config per run dir, or resumed rows would mix efforts
        prev_id = json.loads(rc_path.read_text(encoding="utf-8"))["config"]["config_id"]
        if prev_id != cfg["config_id"]:
            raise SystemExit(
                f"{out_dir} already holds config {prev_id}; use another --run-id"
            )
    return run_id, out_dir


def write_run_config(
    out_dir: Path, run_id: str, cfg: dict[str, Any], flags: Any, **extra: Any
) -> None:
    """run_config.json: the full config object, what was actually sent (null = not sent), and context."""
    payload = {
        "run_id": run_id,
        "config": cfg,
        "request_flags": flags,
        **extra,
        "context": run_context(),
    }
    (out_dir / "run_config.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def thinking_param(cfg: dict[str, Any]) -> Optional[dict[str, str]]:
    """Anthropic `thinking` request field for a config: None keeps the model's default (adaptive)."""
    if cfg["thinking"] != "off":
        return None
    model = cfg["model"]
    if model.startswith("claude-sonnet-5-5"):
        return {"type": "between_tools"}  # Sonnet 5.5 rejects "disabled"
    if model.startswith("claude-haiku-5-5"):
        return {"type": "disabled"}
    raise SystemExit(f"{model} cannot turn thinking off")


class ResultsFile:
    """results.jsonl on a GCS FUSE mount: rows are buffered and the whole file is rewritten.

    FUSE objects are written once and closed (no appends), so this rewrites the full file every
    `every` added rows as a checkpoint and on `flush()`. Existing rows are loaded for resume; a new
    row for the same id replaces the old one.
    """

    def __init__(self, path: Path, key: str, every: int = 200) -> None:
        self.path, self.key, self.every = path, key, every
        self.recs: dict[str, dict[str, Any]] = {}
        if path.exists():
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        self.recs[r[key]] = r
        self._added = 0
        self._lock = threading.Lock()

    def done(self) -> set[str]:
        """Ids with a successful row: these are skipped on resume."""
        return {k for k, r in self.recs.items() if not r.get("error")}

    def add(self, rec: dict[str, Any]) -> bool:
        """Add a row; returns True when this add triggered a checkpoint rewrite."""
        with self._lock:
            self.recs[rec[self.key]] = rec
            self._added += 1
            if self._added % self.every == 0:
                self._write()
                return True
            return False

    def flush(self) -> None:
        with self._lock:
            self._write()

    def _write(self) -> None:
        text = "".join(
            json.dumps(r, ensure_ascii=False) + "\n" for r in self.recs.values()
        )
        with open(self.path, "w", encoding="utf-8") as f:  # one write, then close
            f.write(text)
