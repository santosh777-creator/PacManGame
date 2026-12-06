"""Depth-First Search (DFS) pathfinding algorithm for Ghost: Blaze."""

from __future__ import annotations

import time
from typing import Dict, List, Optional, Set

from algorithms.base import GridPos, SearchResult, reconstruct_path


def dfs_search(maze, start: GridPos, goal: GridPos) -> SearchResult:
    """
    Find a valid path from start to goal using iterative Depth-First Search.
    Uses a Python list as a LIFO stack; does not guarantee the shortest path.
    """
    t0 = time.perf_counter()

    if not maze.is_walkable(start) or not maze.is_walkable(goal):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="DFS",
            execution_time_ms=elapsed_ms,
            success=False,
            stuck=True,
        )

    stack: List[GridPos] = [start]
    visited: Set[GridPos] = {start}
    parent: Dict[GridPos, Optional[GridPos]] = {start: None}
    explored: List[GridPos] = []
    nodes_expanded = 0
    nodes_generated = 1

    found = False
    while stack:
        current = stack.pop()
        nodes_expanded += 1
        explored.append(current)

        if current == goal:
            found = True
            break

        # Explore neighbors deeply; reversing push order keeps (Up, Right, Down, Left) priority
        for neighbor in reversed(maze.get_neighbors(current)):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                stack.append(neighbor)
                nodes_generated += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if found:
        path = reconstruct_path(parent, goal)
        return SearchResult(
            algorithm="DFS",
            path=path,
            explored=explored,
            nodes_expanded=nodes_expanded,
            nodes_generated=nodes_generated,
            path_length=max(0, len(path) - 1),
            execution_time_ms=elapsed_ms,
            success=True,
            stuck=False,
        )

    return SearchResult(
        algorithm="DFS",
        path=[],
        explored=explored,
        nodes_expanded=nodes_expanded,
        nodes_generated=nodes_generated,
        path_length=0,
        execution_time_ms=elapsed_ms,
        success=False,
        stuck=True,
    )
