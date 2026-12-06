"""Steepest-Ascent Hill Climbing pathfinding algorithm for Ghost: Hunter."""

from __future__ import annotations

import random
import time
from typing import List, Set

from algorithms.base import GridPos, SearchResult


def hill_climbing_search(
    maze,
    start: GridPos,
    goal: GridPos,
    allow_recovery: bool = False,
) -> SearchResult:
    """
    Steepest-Ascent Hill Climbing (minimizing Manhattan distance to goal).

    At each step, evaluates all valid neighboring tiles and selects the neighbor
    with the strictly lowest Manhattan distance to the goal.

    Stuck detection:
    - Dead end: no unvisited neighbors remain.
    - Local minimum / plateau: no neighbor has a strictly smaller heuristic
      distance than the current tile.

    When stuck:
    - Demonstrates the genuine limitation of basic Hill Climbing by reporting
      stuck=True and success=False (never silently falling back to A*).
    - If allow_recovery=True (used in live gameplay so Hunter can keep moving
      after getting stuck), records recovery_triggered=True and appends a
      random/escape step to the partial path so the ghost can recover on the next
      move while clearly counting the stuck event.
    """
    t0 = time.perf_counter()

    if not maze.is_walkable(start) or not maze.is_walkable(goal):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="Hill Climbing",
            execution_time_ms=elapsed_ms,
            success=False,
            stuck=True,
        )

    current = start
    path: List[GridPos] = [current]
    explored: List[GridPos] = [current]
    visited: Set[GridPos] = {current}
    nodes_expanded = 1
    nodes_generated = 1
    stuck = False
    recovery_triggered = False

    max_steps = maze.rows * maze.cols

    while current != goal and len(path) < max_steps:
        current_h = maze.manhattan_distance(current, goal)
        neighbors = maze.get_neighbors(current)
        nodes_generated += len(neighbors)

        best_neighbor = None
        best_h = current_h

        for neighbor in neighbors:
            if neighbor in visited:
                continue
            h = maze.manhattan_distance(neighbor, goal)
            if h < best_h:
                best_h = h
                best_neighbor = neighbor

        if best_neighbor is None:
            # Local minimum, plateau, or dead end reached
            stuck = True
            if allow_recovery and neighbors:
                # Escape recovery: pick an unvisited neighbor if possible, else any valid neighbor
                unvisited = [n for n in neighbors if n not in visited]
                escape = random.choice(unvisited) if unvisited else random.choice(neighbors)
                path.append(escape)
                explored.append(escape)
                recovery_triggered = True
            break

        current = best_neighbor
        visited.add(current)
        path.append(current)
        explored.append(current)
        nodes_expanded += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    success = (current == goal) and not stuck

    return SearchResult(
        algorithm="Hill Climbing",
        path=path if (success or allow_recovery) else [],
        explored=explored,
        nodes_expanded=nodes_expanded,
        nodes_generated=nodes_generated,
        path_length=max(0, len(path) - 1) if success else 0,
        execution_time_ms=elapsed_ms,
        success=success,
        stuck=stuck,
        recovery_triggered=recovery_triggered,
    )
