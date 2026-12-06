"""A* Search pathfinding algorithm for Ghost: Phantom."""

from __future__ import annotations

import heapq
import time
from typing import Dict, List, Optional, Set, Tuple

from algorithms.base import GridPos, SearchResult, reconstruct_path


def astar_search(maze, start: GridPos, goal: GridPos) -> SearchResult:
    """
    Find the optimal shortest path from start to goal using A* with Manhattan distance.
    Uses heapq as a priority queue with f(n) = g(n) + h(n).
    """
    t0 = time.perf_counter()

    if not maze.is_walkable(start) or not maze.is_walkable(goal):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="A*",
            execution_time_ms=elapsed_ms,
            success=False,
            stuck=True,
        )

    h_start = maze.manhattan_distance(start, goal)
    # Heap items: (f_score, g_score, tie_breaker, position)
    counter = 0
    open_heap: List[Tuple[int, int, int, GridPos]] = [(h_start, 0, counter, start)]
    g_score: Dict[GridPos, int] = {start: 0}
    parent: Dict[GridPos, Optional[GridPos]] = {start: None}
    closed_set: Set[GridPos] = set()
    explored: List[GridPos] = []
    nodes_expanded = 0
    nodes_generated = 1

    found = False
    while open_heap:
        _, curr_g, _, current = heapq.heappop(open_heap)
        if current in closed_set:
            continue

        closed_set.add(current)
        nodes_expanded += 1
        explored.append(current)

        if current == goal:
            found = True
            break

        for neighbor in maze.get_neighbors(current):
            if neighbor in closed_set:
                continue
            tentative_g = curr_g + 1
            if tentative_g < g_score.get(neighbor, 10**9):
                g_score[neighbor] = tentative_g
                parent[neighbor] = current
                f_score = tentative_g + maze.manhattan_distance(neighbor, goal)
                counter += 1
                heapq.heappush(open_heap, (f_score, tentative_g, counter, neighbor))
                nodes_generated += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if found:
        path = reconstruct_path(parent, goal)
        return SearchResult(
            algorithm="A*",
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
        algorithm="A*",
        path=[],
        explored=explored,
        nodes_expanded=nodes_expanded,
        nodes_generated=nodes_generated,
        path_length=0,
        execution_time_ms=elapsed_ms,
        success=False,
        stuck=True,
    )
