"""
LLM Log Analyzer — a streaming pipeline over LLM request logs.
Reads a JSONL log line-by-line, parses each into a typed record, filters, and
aggregates into stats (cost, latency percentiles, error rate, per-model breakdown).

Why this exists (the real use case):
Every company running LLMs in production logs each API call. Someone has to answer
"what did we spend yesterday, how slow are we (p95), what's our error rate, which
model costs the most?" This tool answers that from raw logs — the bread-and-butter
of running LLMs in prod, and exactly what an LLMOps/GenAI engineer is paid to know.
"""
from __future__ import annotations
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Iterator, Iterable

# Price per 1M tokens (input, output) — illustrative; update to your provider's rates.
PRICES = {"gpt-4o": (2.50, 10.0), "gpt-4o-mini": (0.15, 0.60), "claude": (0.80, 4.0)}


@dataclass(frozen=True, slots=True)
class LogRecord:
    ts: float
    model: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    status: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    @property
    def cost_usd(self) -> float:
        pin, pout = PRICES.get(self.model, (0.0, 0.0))
        return self.prompt_tokens / 1e6 * pin + self.completion_tokens / 1e6 * pout


# --- Stage 1: read raw lines (streaming — never loads the whole file) -------
def read_lines(path: Path) -> Iterator[str]:
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield line


# --- Stage 2: parse into typed records; bad lines go to on_error ------------
def parse_records(lines: Iterable[str], *, on_error: list[str] | None = None) -> Iterator[LogRecord]:
    for line in lines:
        try:
            raw = json.loads(line)
            yield LogRecord(
                ts=float(raw["ts"]), model=str(raw["model"]),
                latency_ms=float(raw["latency_ms"]),
                prompt_tokens=int(raw["prompt_tokens"]),
                completion_tokens=int(raw["completion_tokens"]),
                status=int(raw["status"]),
            )
        except (json.JSONDecodeError, ValueError, KeyError, TypeError):
            if on_error is not None:
                on_error.append(line)


# --- Stage 3: filter (keyword-only knobs) -----------------------------------
def filter_records(records: Iterable[LogRecord], *, model: str | None = None,
                   only_ok: bool = False, min_latency_ms: float | None = None) -> Iterator[LogRecord]:
    for r in records:
        if model is not None and r.model != model:
            continue
        if only_ok and not r.ok:
            continue
        if min_latency_ms is not None and r.latency_ms < min_latency_ms:
            continue
        yield r


# --- Stage 4: NEW — aggregate the stream into stats -------------------------
def _percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = max(0, min(len(sorted_vals) - 1, int(round((p / 100) * (len(sorted_vals) - 1)))))
    return sorted_vals[k]


@dataclass
class Stats:
    count: int
    errors: int
    total_tokens: int
    total_cost_usd: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    per_model: dict[str, int]

    @property
    def error_rate(self) -> float:
        return self.errors / self.count if self.count else 0.0

    def summary(self) -> str:
        lines = [
            f"requests        : {self.count}",
            f"error rate      : {self.error_rate:.1%}  ({self.errors} non-2xx)",
            f"total tokens    : {self.total_tokens:,}",
            f"total cost      : ${self.total_cost_usd:.4f}",
            f"latency p50/p95/p99 : {self.p50_ms:.0f} / {self.p95_ms:.0f} / {self.p99_ms:.0f} ms",
            f"by model        : {self.per_model}",
        ]
        return "\n".join(lines)


def aggregate(records: Iterable[LogRecord]) -> Stats:
    """Consume the stream ONCE and roll everything up."""
    count = errors = total_tokens = 0
    total_cost = 0.0
    latencies: list[float] = []
    per_model: dict[str, int] = {}
    for r in records:
        count += 1
        if not r.ok:
            errors += 1
        total_tokens += r.total_tokens
        total_cost += r.cost_usd
        latencies.append(r.latency_ms)
        per_model[r.model] = per_model.get(r.model, 0) + 1
    latencies.sort()
    return Stats(count, errors, total_tokens, round(total_cost, 6),
                 _percentile(latencies, 50), _percentile(latencies, 95),
                 _percentile(latencies, 99), per_model)


# --- The pipeline, composed: lines -> records -> filter -> stats ------------
def analyze(path: Path, **filter_kwargs) -> Stats:
    errors: list[str] = []
    records = parse_records(read_lines(path), on_error=errors)
    kept = filter_records(records, **filter_kwargs)
    stats = aggregate(kept)
    if errors:
        print(f"[warn] skipped {len(errors)} malformed line(s)")
    return stats


if __name__ == "__main__":
    import sys
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("sample.log")
    print("=== ALL requests ===")
    print(analyze(path).summary())
    print("\n=== gpt-4o, successful only ===")
    print(analyze(path, model="gpt-4o", only_ok=True).summary())
