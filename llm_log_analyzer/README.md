# LLM Log Analyzer

A streaming pipeline that turns raw LLM request logs (JSONL) into operational stats:
total cost, token usage, latency p50/p95/p99, error rate, and a per-model breakdown.

## Why
Anyone running LLMs in production needs to answer "what did we spend, how slow are we,
what's our error rate, which model dominates?" This computes that from logs, streaming
line-by-line so it handles huge files without loading them into memory.

## Run
```bash
python analyzer.py                # uses sample.log
python analyzer.py your.log       # your own JSONL
```

## Design notes
- Each stage is a generator (`read_lines -> parse_records -> filter_records -> aggregate`)
  so memory stays flat regardless of file size.
- `LogRecord` is a frozen, slotted dataclass: immutable + low memory.
- Malformed lines are diverted to `on_error`, never crash the run.
