# Core baseline
Synthetic deterministic point and timestamp inputs, 1k/10k/50k rows. Runtime and Python allocation peaks measured separately for nearest and temporal buckets. Input allocation excluded; tracemalloc is not RSS. No timing thresholds or claims of production latency. Run `PYTHONPATH=. python scripts/benchmark_core.py` from apps/api.
