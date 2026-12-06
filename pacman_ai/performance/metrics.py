"""Performance measurement, aggregation, and memory profiling utilities."""

from __future__ import annotations

import tracemalloc
from dataclasses import dataclass, field
from typing import Callable, Dict, List

from algorithms.base import SearchResult

ALGORITHM_ORDER = ["BFS", "A*", "DFS", "Hill Climbing"]


@dataclass
class AlgorithmStats:
    """Aggregated performance statistics for one pathfinding algorithm."""

    algorithm: str
    replanning_count: int = 0
    success_count: int = 0
    stuck_count: int = 0

    total_time_ms: float = 0.0
    min_time_ms: float = float("inf")
    max_time_ms: float = 0.0
    last_time_ms: float = 0.0

    total_nodes_expanded: int = 0
    last_nodes_expanded: int = 0

    total_nodes_generated: int = 0
    last_nodes_generated: int = 0

    total_path_length: int = 0
    last_path_length: int = 0

    total_memory_bytes: int = 0
    memory_samples: int = 0
    last_memory_bytes: int = 0

    def record(self, result: SearchResult) -> None:
        """Update aggregate metrics with a single SearchResult."""
        self.replanning_count += 1
        if result.success:
            self.success_count += 1
            self.total_path_length += result.path_length
        if result.stuck:
            self.stuck_count += 1

        t = result.execution_time_ms
        self.total_time_ms += t
        if t < self.min_time_ms:
            self.min_time_ms = t
        if t > self.max_time_ms:
            self.max_time_ms = t
        self.last_time_ms = t

        self.total_nodes_expanded += result.nodes_expanded
        self.last_nodes_expanded = result.nodes_expanded

        self.total_nodes_generated += result.nodes_generated
        self.last_nodes_generated = result.nodes_generated

        self.last_path_length = result.path_length

        if result.memory_bytes > 0:
            self.total_memory_bytes += result.memory_bytes
            self.memory_samples += 1
            self.last_memory_bytes = result.memory_bytes

    @property
    def avg_time_ms(self) -> float:
        return self.total_time_ms / self.replanning_count if self.replanning_count else 0.0

    @property
    def safe_min_time_ms(self) -> float:
        return self.min_time_ms if self.replanning_count else 0.0

    @property
    def avg_nodes_expanded(self) -> float:
        return (
            self.total_nodes_expanded / self.replanning_count
            if self.replanning_count
            else 0.0
        )

    @property
    def avg_nodes_generated(self) -> float:
        return (
            self.total_nodes_generated / self.replanning_count
            if self.replanning_count
            else 0.0
        )

    @property
    def avg_path_length(self) -> float:
        return (
            self.total_path_length / self.success_count
            if self.success_count
            else 0.0
        )

    @property
    def avg_memory_bytes(self) -> float:
        return (
            self.total_memory_bytes / self.memory_samples
            if self.memory_samples
            else 0.0
        )

    @property
    def success_rate(self) -> float:
        return (
            (self.success_count / self.replanning_count) * 100.0
            if self.replanning_count
            else 0.0
        )


class MetricsTracker:
    """Tracks live gameplay search metrics separately from controlled benchmarks."""

    def __init__(self) -> None:
        self.live_stats: Dict[str, AlgorithmStats] = {
            name: AlgorithmStats(name) for name in ALGORITHM_ORDER
        }
        self.live_history: List[SearchResult] = []

    def reset_live(self) -> None:
        """Reset all live gameplay metrics."""
        self.live_stats = {name: AlgorithmStats(name) for name in ALGORITHM_ORDER}
        self.live_history.clear()

    def record_live_search(self, result: SearchResult) -> None:
        """Record a single live gameplay search result."""
        if result.algorithm not in self.live_stats:
            self.live_stats[result.algorithm] = AlgorithmStats(result.algorithm)
        self.live_stats[result.algorithm].record(result)
        self.live_history.append(result)

    @staticmethod
    def measure_memory(fn: Callable[..., SearchResult], *args, **kwargs) -> int:
        """
        Measure peak memory allocated (in bytes) during an isolated call to fn.
        Kept separate from time.perf_counter() timing to avoid profiler overhead.
        """
        was_tracing = tracemalloc.is_tracing()
        if not was_tracing:
            tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            fn(*args, **kwargs)
            _, peak = tracemalloc.get_traced_memory()
            return int(peak)
        finally:
            if not was_tracing:
                tracemalloc.stop()
