"""Optimized analytics and LRU caching utilities retained from Lab 09."""

from functools import lru_cache
from threading import Lock
from typing import Dict, Sequence, Tuple

import numpy as np


def compute_statistics_numpy(values: Sequence[float]) -> Dict[str, float]:
    """Compute summary statistics using vectorized NumPy operations.

    Args:
        values: Numeric result scores.

    Returns:
        Dictionary with average, minimum, maximum, and standard deviation.
    """
    if not values:
        return {"average": 0.0, "minimum": 0.0, "maximum": 0.0, "std": 0.0}

    arr = np.asarray(values, dtype=np.float64)
    return {
        "average": round(float(arr.mean()), 4),
        "minimum": float(arr.min()),
        "maximum": float(arr.max()),
        "std": round(float(arr.std()), 4),
    }


@lru_cache(maxsize=256)
def _cached_numpy_summary(
    sport_id: int, version: int, scores_tuple: Tuple[float, ...]
) -> Tuple[float, float, float, float, int]:
    """Memoize vectorized summary statistics keyed by sport_id, version, and score values."""
    stats = compute_statistics_numpy(scores_tuple)
    return (
        stats["average"],
        stats["minimum"],
        stats["maximum"],
        stats["std"],
        len(scores_tuple),
    )


class AnalyticsVersionRegistry:
    """Thread-safe cache version tracker for invalidating analytics on mutations."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._versions: Dict[int, int] = {}

    def get_version(self, sport_id: int) -> int:
        """Return current cache version for a sport discipline."""
        with self._lock:
            return self._versions.get(sport_id, 1)

    def invalidate(self, sport_id: int) -> int:
        """Bump version for a sport discipline to invalidate cached statistics."""
        with self._lock:
            next_version = self._versions.get(sport_id, 1) + 1
            self._versions[sport_id] = next_version
            return next_version

    def invalidate_all(self) -> None:
        """Clear all tracked versions and reset the underlying LRU cache."""
        with self._lock:
            self._versions.clear()
        _cached_numpy_summary.cache_clear()

    def get_summary(self, sport_id: int, scores: Sequence[float]) -> Dict[str, float]:
        """Return cached vectorized statistics for the current discipline version."""
        version = self.get_version(sport_id)
        avg_val, min_val, max_val, std_val, count_val = _cached_numpy_summary(
            sport_id, version, tuple(scores)
        )
        return {
            "count": float(count_val),
            "average": avg_val,
            "minimum": min_val,
            "maximum": max_val,
            "std": std_val,
        }

    def cache_info(self) -> Dict[str, int]:
        """Expose LRU cache hit/miss metrics."""
        info = _cached_numpy_summary.cache_info()
        return {
            "hits": info.hits,
            "misses": info.misses,
            "currsize": info.currsize,
            "maxsize": info.maxsize or 0,
        }


analytics_cache = AnalyticsVersionRegistry()
