"""Performance benchmark (`make bench` -> docs/perf-report.md)."""

from mool_pipeline.bench.runner import BenchResult, run_benchmark

__all__ = ["BenchResult", "run_benchmark"]
