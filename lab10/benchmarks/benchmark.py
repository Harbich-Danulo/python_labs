"""Lightweight performance benchmark verifying NumPy and LRU optimizations in Lab 10."""

import time

from sport_results.analytics import analytics_cache, compute_statistics_numpy


def run_quick_benchmark() -> None:
    """Measure NumPy stats and LRU cache speedup on 100,000 scores."""
    scores = [10.0 + (i % 500) * 0.01 for i in range(100_000)]

    analytics_cache.invalidate_all()
    t0 = time.perf_counter()
    _ = compute_statistics_numpy(scores)
    t1 = time.perf_counter()

    _ = analytics_cache.get_summary(1, scores)
    t2 = time.perf_counter()
    _ = analytics_cache.get_summary(1, scores)
    t3 = time.perf_counter()

    print(f"NumPy statistics (100k): {(t1 - t0) * 1000:.3f} ms")
    print(f"LRU cache miss (100k):   {(t2 - t1) * 1000:.3f} ms")
    print(f"LRU cache hit (100k):    {(t3 - t2) * 1000:.6f} ms")


if __name__ == "__main__":
    run_quick_benchmark()
