"""Automated verification, benchmark CSV generation, and screenshot capture."""

from __future__ import annotations

import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

import pygame
from algorithms import astar_search, bfs_search, dfs_search, hill_climbing_search
from game import GameState, PacManAIGame
from maze import Maze
from performance.benchmark import BenchmarkRunner
from performance.export_csv import export_benchmark_csv


def verify_algorithms() -> None:
    maze = Maze()
    start = maze.ghost_spawns[0]
    goal = maze.pacman_spawn

    bfs_res = bfs_search(maze, start, goal)
    astar_res = astar_search(maze, start, goal)
    dfs_res = dfs_search(maze, start, goal)
    hc_res = hill_climbing_search(maze, start, goal, allow_recovery=False)

    assert bfs_res.success and len(bfs_res.path) > 1, "BFS failed to find path"
    assert astar_res.success and len(astar_res.path) > 1, "A* failed to find path"
    assert dfs_res.success and len(dfs_res.path) > 1, "DFS failed to find path"
    assert bfs_res.path_length == astar_res.path_length, (
        f"BFS ({bfs_res.path_length}) and A* ({astar_res.path_length}) shortest lengths differ"
    )
    assert dfs_res.path_length >= bfs_res.path_length, "DFS shorter than optimal?"

    for res in (bfs_res, astar_res, dfs_res):
        for pos in res.path:
            assert maze.is_walkable(pos), f"{res.algorithm} stepped into wall at {pos}"

    # Verify unreachable target handling (wall tile)
    wall_pos = (0, 0)
    for fn in (bfs_search, astar_search, dfs_search, hill_climbing_search):
        bad = fn(maze, start, wall_pos)
        assert not bad.success and bad.stuck, f"{fn.__name__} should fail on wall target"

    print(
        f"[OK] Algorithms verified: BFS len={bfs_res.path_length}, "
        f"A* len={astar_res.path_length} (expanded {astar_res.nodes_expanded} vs BFS {bfs_res.nodes_expanded}), "
        f"DFS len={dfs_res.path_length}, HC stuck={hc_res.stuck}"
    )


def verify_benchmark_and_csv() -> BenchmarkRunner:
    maze = Maze()
    runner = BenchmarkRunner(maze, num_trials=120, seed=42)
    stats = runner.run_all_sync()

    assert len(runner.records) == 120 * 4, "Expected 480 trial records"
    csv_path = export_benchmark_csv(
        runner.records, os.path.join(CURRENT_DIR, "pacman_algorithm_benchmark.csv")
    )
    assert os.path.exists(csv_path), "CSV file was not created"

    print("[OK] Benchmark 120 trials complete. Summary:")
    for name, st in stats.items():
        print(
            f"  {name:14s} | avg={st.avg_time_ms:.4f}ms "
            f"(min={st.safe_min_time_ms:.4f}, max={st.max_time_ms:.4f}) | "
            f"exp={st.avg_nodes_expanded:.1f} | len={st.avg_path_length:.1f} | "
            f"mem={st.avg_memory_bytes:.0f}B | succ={st.success_rate:.1f}% | stuck={st.stuck_count}"
        )
    return runner


def verify_game_and_capture_screenshots(runner: BenchmarkRunner) -> None:
    assets_dir = os.path.join(CURRENT_DIR, "assets")
    os.makedirs(assets_dir, exist_ok=True)

    game = PacManAIGame(headless=True)

    # 1. Menu screenshot
    game.draw()
    pygame.image.save(game.screen, os.path.join(assets_dir, "screenshot_menu.png"))

    # 2. AI Visualization Mode screenshot (simulate 2.5 seconds of gameplay)
    game.start_gameplay(ai_viz=True)
    for _ in range(150):
        game.update(1.0 / 60.0)
    game.draw()
    pygame.image.save(
        game.screen, os.path.join(assets_dir, "screenshot_ai_visualization.png")
    )

    # 3. Live Performance Dashboard screenshot
    game.show_dashboard = True
    game.draw()
    pygame.image.save(game.screen, os.path.join(assets_dir, "screenshot_dashboard.png"))

    # 4. Benchmark Mode screenshot
    game.show_dashboard = False
    game.benchmark = runner
    game.state = GameState.BENCHMARK
    game.draw()
    pygame.image.save(game.screen, os.path.join(assets_dir, "screenshot_benchmark.png"))

    # 5. Verify collision detection reduces lives
    initial_lives = game.pacman.lives
    game.state = GameState.PLAYING
    game.pacman.invulnerable_timer = 0.0
    game.ghosts[0].tile = game.pacman.tile
    game.ghosts[0].target_tile = game.pacman.tile
    game.ghosts[0].progress = 0.0
    game.update(1.0 / 60.0)
    assert game.pacman.lives == initial_lives - 1, "Collision detection did not reduce lives"

    pygame.quit()
    print("[OK] Game loop, collision detection, and 4 screenshots verified in assets/.")


if __name__ == "__main__":
    verify_algorithms()
    bench = verify_benchmark_and_csv()
    verify_game_and_capture_screenshots(bench)
    print("[ALL CHECKS PASSED]")
