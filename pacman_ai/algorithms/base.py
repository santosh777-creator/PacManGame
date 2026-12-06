"""Shared data structures and helper utilities for pathfinding algorithms."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

GridPos = Tuple[int, int]


@dataclass
class SearchResult:
    """Standardized output of a single pathfinding search."""

    algorithm: str
    path: List[GridPos] = field(default_factory=list)
    explored: List[GridPos] = field(default_factory=list)
    nodes_expanded: int = 0
    nodes_generated: int = 0
    path_length: int = 0
    execution_time_ms: float = 0.0
    memory_bytes: int = 0
    success: bool = False
    stuck: bool = False
    recovery_triggered: bool = False


def reconstruct_path(
    parent: Dict[GridPos, Optional[GridPos]], goal: GridPos
) -> List[GridPos]:
    """Reconstruct path from start to goal using parent pointers."""
    path: List[GridPos] = []
    curr: Optional[GridPos] = goal
    while curr is not None:
        path.append(curr)
        curr = parent.get(curr)
    path.reverse()
    return path
