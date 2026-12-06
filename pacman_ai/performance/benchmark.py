"""Controlled Fair Benchmarking system for comparing all four AI algorithms."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

from algorithms import (
    GridPos,
    SearchResult,
    astar_search,
    bfs_search,
    dfs_search,
    hill_climbing_search,
)
from maze import Maze
from performance.metrics import ALGORITHM_ORDER, AlgorithmStats, MetricsTracker


@dataclass
class TrialRecord:
    """Single trial row for CSV export and controlled benchmark analysis."""

    algorithm: str
    trial_number: int
    start_pos: GridPos
    target_pos: GridPos
    execution_time_ms: float
    nodes_expanded: int
    nodes_generated: int
    path_length: int
    memory_bytes: int
    search_success: bool
    stuck_detection: bool


class BenchmarkRunner:
    """
    Runs controlled, independent trials across all four algorithms using identical
    maze, start positions, and target positions.
    """

    def __init__(self, maze: Maze, num_trials: int = 120, seed: int = 42) -> None:
        self.maze = maze
        self.num_trials = max(100, num_trials)
        self.seed = seed

        self.trial_pairs: List[Tuple[GridPos, GridPos]] = []
        self.records: List[TrialRecord] = []
        self.stats: Dict[str, AlgorithmStats] = {}
        self.current_trial_idx: int = 0
        self.completed: bool = False

        self.reset()

    def reset(self) -> None:
        """Generate deterministic (start, target) pairs and clear previous results."""
        rng = random.Random(self.seed)
        walkable = list(self.maze.walkable_tiles)
        self.trial_pairs = []

        while len(self.trial_pairs) < self.num_trials:
            start = rng.choice(walkable)
            target = rng.choice(walkable)
            if start != target and self.maze.manhattan_distance(start, target) >= 4:
                self.trial_pairs.append((start, target))

        self.records = []
        self.stats = {name: AlgorithmStats(name) for name in ALGORITHM_ORDER}
        self.current_trial_idx = 0
        self.completed = False

    def _run_single_trial(self, trial_idx: int) -> None:
        """Execute all four algorithms independently on trial_idx."""
        start, target = self.trial_pairs[trial_idx]
        trial_num = trial_idx + 1

        algo_specs = [
            ("BFS", bfs_search, ()),
            ("A*", astar_search, ()),
            ("DFS", dfs_search, ()),
            ("Hill Climbing", hill_climbing_search, (False,)),
        ]

        for algo_name, fn, extra_args in algo_specs:
            # 1. Pure execution time & search metrics (no tracemalloc overhead)
            result: SearchResult = fn(self.maze, start, target, *extra_args)

            # 2. Isolated memory measurement
            mem_bytes = MetricsTracker.measure_memory(
                fn, self.maze, start, target, *extra_args
            )
            result.memory_bytes = mem_bytes

            self.stats[algo_name].record(result)
            self.records.append(
                TrialRecord(
                    algorithm=algo_name,
                    trial_number=trial_num,
                    start_pos=start,
                    target_pos=target,
                    execution_time_ms=result.execution_time_ms,
                    nodes_expanded=result.nodes_expanded,
                    nodes_generated=result.nodes_generated,
                    path_length=result.path_length,
                    memory_bytes=mem_bytes,
                    search_success=result.success,
                    stuck_detection=result.stuck,
                )
            )

    def step(self, batch_size: int = 5) -> bool:
        """
        Advance benchmark by up to batch_size trials.
        Returns True when all trials are complete.
        """
        if self.completed:
            return True

        end_idx = min(self.current_trial_idx + batch_size, self.num_trials)
        for idx in range(self.current_trial_idx, end_idx):
            self._run_single_trial(idx)

        self.current_trial_idx = end_idx
        if self.current_trial_idx >= self.num_trials:
            self.completed = True
        return self.completed

    def run_all_sync(self) -> Dict[str, AlgorithmStats]:
        """Run all remaining trials synchronously and return summary stats."""
        while not self.completed:
            self.step(batch_size=self.num_trials)
        return self.stats

    @property
    def progress_ratio(self) -> float:
        return self.current_trial_idx / self.num_trials if self.num_trials else 1.0
