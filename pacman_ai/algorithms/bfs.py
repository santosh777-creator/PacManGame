"""Breadth-First Search (BFS) pathfinding algorithm for Ghost: Shadow."""

from __future__ import annotations

import time
from collections import deque
from typing import Dict, List, Optional, Set

from algorithms.base import GridPos, SearchResult, reconstruct_path


def bfs_search(maze, start: GridPos, goal: GridPos) -> SearchResult:
    """
    Find the shortest path from start to goal in an unweighted grid using BFS.
    Uses collections.deque as a FIFO queue and tracks visited & parent pointers.
    """
    t0 = time.perf_counter()

    if not maze.is_walkable(start) or not maze.is_walkable(goal):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="BFS",
            execution_time_ms=elapsed_ms,
            success=False,
            stuck=True,
        )

    queue: deque[GridPos] = deque([start])
    visited: Set[GridPos] = {start}
    parent: Dict[GridPos, Optional[GridPos]] = {start: None}
    explored: List[GridPos] = []
    nodes_expanded = 0
    nodes_generated = 1

    found = False
    while queue:
        current = queue.popleft()
        nodes_expanded += 1
        explored.append(current)

        if current == goal:
            found = True
            break

        for neighbor in maze.get_neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                queue.append(neighbor)
                nodes_generated += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if found:
        path = reconstruct_path(parent, goal)
        return SearchResult(
            algorithm="BFS",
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
        algorithm="BFS",
        path=[],
        explored=explored,
        nodes_expanded=nodes_expanded,
        nodes_generated=nodes_generated,
        path_length=0,
        execution_time_ms=elapsed_ms,
        success=False,
        stuck=True,
    )
