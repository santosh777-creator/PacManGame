"""CSV export utilities for benchmark trials and live gameplay metrics."""

from __future__ import annotations

import csv
import os
from typing import Dict, List, TYPE_CHECKING

if TYPE_CHECKING:
    from performance.benchmark import TrialRecord
    from performance.metrics import AlgorithmStats

CSV_COLUMNS = [
    "Algorithm",
    "Trial Number",
    "Start Position",
    "Target Position",
    "Execution Time (ms)",
    "Nodes Expanded",
    "Nodes Generated",
    "Path Length",
    "Memory Usage (bytes)",
    "Search Success",
    "Stuck Detection",
]


def export_benchmark_csv(
    records: List[TrialRecord],
    filepath: str = "pacman_algorithm_benchmark.csv",
) -> str:
    """Export controlled benchmark trial records to CSV. Returns absolute filepath."""
    abs_path = os.path.abspath(filepath)
    with open(abs_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for rec in records:
            writer.writerow(
                [
                    rec.algorithm,
                    rec.trial_number,
                    f"{rec.start_pos}",
                    f"{rec.target_pos}",
                    f"{rec.execution_time_ms:.4f}",
                    rec.nodes_expanded,
                    rec.nodes_generated,
                    rec.path_length,
                    rec.memory_bytes,
                    rec.search_success,
                    rec.stuck_detection,
                ]
            )
    return abs_path


def export_live_csv(
    stats: Dict[str, AlgorithmStats],
    filepath: str = "pacman_live_metrics.csv",
) -> str:
    """Export aggregated live gameplay metrics to CSV. Returns absolute filepath."""
    abs_path = os.path.abspath(filepath)
    with open(abs_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Algorithm",
                "Replanning Count",
                "Avg Execution Time (ms)",
                "Min Execution Time (ms)",
                "Max Execution Time (ms)",
                "Avg Nodes Expanded",
                "Avg Nodes Generated",
                "Avg Path Length",
                "Avg Memory Usage (bytes)",
                "Success Rate (%)",
                "Stuck Count",
            ]
        )
        for algo_name, st in stats.items():
            writer.writerow(
                [
                    algo_name,
                    st.replanning_count,
                    f"{st.avg_time_ms:.4f}",
                    f"{st.safe_min_time_ms:.4f}",
                    f"{st.max_time_ms:.4f}",
                    f"{st.avg_nodes_expanded:.2f}",
                    f"{st.avg_nodes_generated:.2f}",
                    f"{st.avg_path_length:.2f}",
                    f"{st.avg_memory_bytes:.0f}",
                    f"{st.success_rate:.1f}",
                    st.stuck_count,
                ]
            )
    return abs_path
