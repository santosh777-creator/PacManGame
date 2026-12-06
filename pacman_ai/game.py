"""Main game controller managing modes, loop, rendering, and user input."""

from __future__ import annotations

import math
import os
import pygame
from enum import Enum, auto
from typing import List, Optional

from algorithms import astar_search, bfs_search, dfs_search, hill_climbing_search
from ghost import Ghost
from maze import Maze
from pacman import DIR_DOWN, DIR_LEFT, DIR_RIGHT, DIR_UP, PacMan
from performance.benchmark import BenchmarkRunner
from performance.dashboard import ALGO_COLORS, PerformanceDashboard
from performance.export_csv import export_benchmark_csv, export_live_csv
from performance.metrics import MetricsTracker

SCREEN_WIDTH = 980
SCREEN_HEIGHT = 700
FPS = 60


class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    GAME_OVER = auto()
    VICTORY = auto()
    BENCHMARK = auto()


class PacManAIGame:
    """Complete Pac-Man AI Comparative Pathfinding application."""

    def __init__(self, headless: bool = False) -> None:
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.init()
        pygame.display.set_caption("Pac-Man AI: Comparative Pathfinding Algorithms")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_title = pygame.font.SysFont("consolas", 30, bold=True)
        self.font_large = pygame.font.SysFont("consolas", 22, bold=True)
        self.font_med = pygame.font.SysFont("consolas", 16, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 13)
        self.font_ghost_lbl = pygame.font.SysFont("consolas", 11, bold=True)

        self.maze = Maze(tile_size=28)
        self.maze_offset_x = 24
        self.maze_offset_y = 60

        self.pacman = PacMan(self.maze, speed_tiles_per_sec=5.5)
        self.ghosts: List[Ghost] = self._create_ghosts()
        self.metrics = MetricsTracker()
        self.dashboard = PerformanceDashboard()
        self.benchmark: Optional[BenchmarkRunner] = None

        self.state = GameState.MENU
        self.ai_viz_mode = False
        self.show_paths = False
        self.show_dashboard = False
        self.menu_index = 0
        self.tick_count = 0

        self.toast_message = ""
        self.toast_timer = 0.0
        self.benchmark_exported = False
        self.running = True

    def _create_ghosts(self) -> List[Ghost]:
        spawns = self.maze.ghost_spawns
        return [
            Ghost(
                name="Shadow",
                algorithm_name="BFS",
                color=(255, 50, 50),
                spawn_tile=spawns[0],
                search_fn=bfs_search,
                maze=self.maze,
                speed_tiles_per_sec=4.2,
            ),
            Ghost(
                name="Phantom",
                algorithm_name="A*",
                color=(0, 235, 255),
                spawn_tile=spawns[1],
                search_fn=astar_search,
                maze=self.maze,
                speed_tiles_per_sec=4.2,
            ),
            Ghost(
                name="Blaze",
                algorithm_name="DFS",
                color=(255, 165, 0),
                spawn_tile=spawns[2],
                search_fn=dfs_search,
                maze=self.maze,
                speed_tiles_per_sec=4.2,
            ),
            Ghost(
                name="Hunter",
                algorithm_name="Hill Climbing",
                color=(185, 75, 255),
                spawn_tile=spawns[3],
                search_fn=hill_climbing_search,
                maze=self.maze,
                speed_tiles_per_sec=4.2,
                is_hill_climbing=True,
            ),
        ]

    def _set_toast(self, msg: str, duration: float = 3.0) -> None:
        self.toast_message = msg
        self.toast_timer = duration

    def start_gameplay(self, ai_viz: bool) -> None:
        """Initialize Normal Mode or AI Visualization Mode."""
        self.maze.reset()
        self.pacman.reset_full()
        for g in self.ghosts:
            g.reset_position()
        self.metrics.reset_live()

        self.ai_viz_mode = ai_viz
        self.show_paths = ai_viz
        self.show_dashboard = False
        self.state = GameState.PLAYING

        # Perform initial search for each ghost
        for g in self.ghosts:
            g.plan_path(self.pacman.tile, metrics=self.metrics)

    def start_benchmark(self) -> None:
        """Initialize Controlled Fair Benchmark Mode."""
        self.benchmark = BenchmarkRunner(self.maze, num_trials=120, seed=42)
        self.benchmark_exported = False
        self.show_dashboard = False
        self.state = GameState.BENCHMARK

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN:
                self._handle_keydown(event.key)

    def _handle_keydown(self, key: int) -> None:
        if self.state == GameState.MENU:
            if key in (pygame.K_UP, pygame.K_w):
                self.menu_index = (self.menu_index - 1) % 4
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.menu_index = (self.menu_index + 1) % 4
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self._activate_menu_choice(self.menu_index)
            elif key == pygame.K_1:
                self._activate_menu_choice(0)
            elif key == pygame.K_2:
                self._activate_menu_choice(1)
            elif key == pygame.K_3:
                self._activate_menu_choice(2)
            elif key in (pygame.K_ESCAPE, pygame.K_q):
                self.running = False
            return

        if key == pygame.K_ESCAPE:
            self.show_dashboard = False
            self.state = GameState.MENU
            return

        if key == pygame.K_e:
            self._handle_export_csv()
            return

        if self.state == GameState.BENCHMARK:
            if key == pygame.K_r:
                self.start_benchmark()
            return

        if self.state in (GameState.GAME_OVER, GameState.VICTORY):
            if key == pygame.K_r:
                self.start_gameplay(self.ai_viz_mode)
            elif key == pygame.K_TAB:
                self.show_dashboard = not self.show_dashboard
            return

        # Active PLAYING state
        if key == pygame.K_TAB:
            self.show_dashboard = not self.show_dashboard
        elif key == pygame.K_v:
            self.show_paths = not self.show_paths
            self._set_toast(
                f"Path visualization: {'ON' if self.show_paths else 'OFF'}", 1.8
            )
        elif key == pygame.K_r:
            self.start_gameplay(self.ai_viz_mode)
        elif not self.show_dashboard:
            if key == pygame.K_UP:
                self.pacman.set_desired_direction(DIR_UP)
            elif key == pygame.K_DOWN:
                self.pacman.set_desired_direction(DIR_DOWN)
            elif key == pygame.K_LEFT:
                self.pacman.set_desired_direction(DIR_LEFT)
            elif key == pygame.K_RIGHT:
                self.pacman.set_desired_direction(DIR_RIGHT)

    def _activate_menu_choice(self, idx: int) -> None:
        if idx == 0:
            self.start_gameplay(ai_viz=False)
        elif idx == 1:
            self.start_gameplay(ai_viz=True)
        elif idx == 2:
            self.start_benchmark()
        elif idx == 3:
            self.running = False

    def _handle_export_csv(self) -> None:
        if self.state == GameState.BENCHMARK and self.benchmark is not None:
            path = export_benchmark_csv(
                self.benchmark.records, "pacman_algorithm_benchmark.csv"
            )
            self._set_toast(f"Exported: {os.path.basename(path)}", 3.5)
        else:
            path = export_live_csv(
                self.metrics.live_stats, "pacman_live_metrics.csv"
            )
            self._set_toast(f"Exported: {os.path.basename(path)}", 3.5)

    def update(self, dt: float) -> None:
        self.tick_count += 1
        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        if self.state == GameState.BENCHMARK and self.benchmark is not None:
            if not self.benchmark.completed:
                finished = self.benchmark.step(batch_size=6)
                if finished and not self.benchmark_exported:
                    path = export_benchmark_csv(
                        self.benchmark.records, "pacman_algorithm_benchmark.csv"
                    )
                    self.benchmark_exported = True
                    self._set_toast(
                        f"Benchmark complete! Saved {os.path.basename(path)}", 4.0
                    )
            return

        if self.state != GameState.PLAYING or self.show_dashboard:
            return

        tile_changed, _ = self.pacman.update(dt)

        if self.maze.remaining_pellets() == 0:
            self.state = GameState.VICTORY
            return

        if tile_changed:
            for g in self.ghosts:
                g.needs_replan = True

        for g in self.ghosts:
            g.update(dt, self.pacman.tile, metrics=self.metrics)

        # Collision detection
        if self.pacman.invulnerable_timer <= 0.0:
            px, py = self.pacman.get_pixel_center(
                self.maze_offset_x, self.maze_offset_y
            )
            hit_dist = self.maze.tile_size * 0.62
            for g in self.ghosts:
                gx, gy = g.get_pixel_center(self.maze_offset_x, self.maze_offset_y)
                if math.hypot(px - gx, py - gy) < hit_dist:
                    self.pacman.lives -= 1
                    if self.pacman.lives <= 0:
                        self.state = GameState.GAME_OVER
                    else:
                        self.pacman.reset_position()
                        for gh in self.ghosts:
                            gh.reset_position()
                            gh.plan_path(self.pacman.tile, metrics=self.metrics)
                    break

    def draw(self) -> None:
        self.screen.fill((10, 13, 24))

        if self.state == GameState.MENU:
            self._draw_menu()
        elif self.state == GameState.BENCHMARK:
            self._draw_benchmark()
        else:
            self._draw_gameplay()
            if self.show_dashboard:
                self.dashboard.draw(
                    self.screen,
                    self.metrics.live_stats,
                    title="LIVE AI PERFORMANCE DASHBOARD",
                    subtitle="TAB: Resume Game  |  E: Export Live CSV  |  ESC: Menu",
                )
            elif self.state == GameState.GAME_OVER:
                self._draw_end_overlay("GAME OVER", (255, 70, 70))
            elif self.state == GameState.VICTORY:
                self._draw_end_overlay("VICTORY! ALL PELLETS COLLECTED", (80, 245, 130))

        if self.toast_timer > 0.0 and self.toast_message:
            self._draw_toast()

        pygame.display.flip()

    def _draw_menu(self) -> None:
        title = self.font_title.render(
            "PAC-MAN AI: COMPARATIVE PATHFINDING", True, (255, 225, 40)
        )
        self.screen.blit(
            title, ((SCREEN_WIDTH - title.get_width()) // 2, 70)
        )

        sub = self.font_med.render(
            "BFS (Shadow)  |  A* (Phantom)  |  DFS (Blaze)  |  Hill Climbing (Hunter)",
            True,
            (175, 195, 235),
        )
        self.screen.blit(sub, ((SCREEN_WIDTH - sub.get_width()) // 2, 118))

        options = [
            ("1. Normal Mode", "Play Pac-Man against all 4 AI ghosts (Arrow keys)"),
            (
                "2. AI Visualization Mode",
                "Watch explored nodes and calculated paths in real time",
            ),
            (
                "3. Benchmark Mode",
                "Run 120 fair controlled trials & auto-export CSV",
            ),
            ("4. Quit", "Exit application"),
        ]

        start_y = 200
        for idx, (label, desc) in enumerate(options):
            selected = idx == self.menu_index
            box = pygame.Rect((SCREEN_WIDTH - 560) // 2, start_y + idx * 92, 560, 74)
            bg = (32, 46, 86) if selected else (20, 27, 50)
            border = (255, 225, 60) if selected else (62, 82, 135)
            pygame.draw.rect(self.screen, bg, box, border_radius=8)
            pygame.draw.rect(self.screen, border, box, 2, border_radius=8)

            lbl_surf = self.font_large.render(
                label, True, (255, 230, 90) if selected else (235, 240, 255)
            )
            desc_surf = self.font_small.render(desc, True, (180, 195, 225))
            self.screen.blit(lbl_surf, (box.x + 20, box.y + 12))
            self.screen.blit(desc_surf, (box.x + 20, box.y + 44))

        hint = self.font_small.render(
            "Use UP/DOWN + ENTER or keys 1-3 to select  |  TAB in game for Live Dashboard",
            True,
            (140, 160, 200),
        )
        self.screen.blit(
            hint, ((SCREEN_WIDTH - hint.get_width()) // 2, SCREEN_HEIGHT - 55)
        )

    def _draw_gameplay(self) -> None:
        # Top HUD
        mode_name = "AI VISUALIZATION MODE" if self.ai_viz_mode else "NORMAL MODE"
        hud_left = self.font_large.render(
            f"SCORE: {self.pacman.score}    LIVES: {self.pacman.lives}    PELLETS: {self.maze.remaining_pellets()}",
            True,
            (255, 235, 110),
        )
        self.screen.blit(hud_left, (24, 18))

        hud_right = self.font_med.render(mode_name, True, (130, 220, 255))
        self.screen.blit(hud_right, (SCREEN_WIDTH - hud_right.get_width() - 24, 22))

        # Maze
        self.maze.draw(
            self.screen,
            self.maze_offset_x,
            self.maze_offset_y,
            pulse_tick=self.tick_count,
        )

        # Path & Explored Visualization
        if self.show_paths:
            for idx, g in enumerate(self.ghosts):
                g.draw_visualization(
                    self.screen,
                    self.maze_offset_x,
                    self.maze_offset_y,
                    layer_index=idx,
                )

        # Entities
        self.pacman.draw(self.screen, self.maze_offset_x, self.maze_offset_y)
        for g in self.ghosts:
            g.draw(
                self.screen,
                self.font_ghost_lbl,
                self.maze_offset_x,
                self.maze_offset_y,
            )

        # Right-hand Live AI Sidebar
        self._draw_sidebar()

    def _draw_sidebar(self) -> None:
        sx = self.maze_offset_x + self.maze.width + 22
        sy = self.maze_offset_y
        sw = SCREEN_WIDTH - sx - 20
        sh = self.maze.height

        panel = pygame.Rect(sx, sy, sw, sh)
        pygame.draw.rect(self.screen, (17, 22, 40), panel, border_radius=8)
        pygame.draw.rect(self.screen, (52, 72, 128), panel, 1, border_radius=8)

        hdr = self.font_med.render("LIVE AI COMPARISON", True, (255, 225, 80))
        self.screen.blit(hdr, (sx + 14, sy + 12))

        y = sy + 44
        for g in self.ghosts:
            st = self.metrics.live_stats[g.algorithm_name]
            card = pygame.Rect(sx + 12, y, sw - 24, 102)
            pygame.draw.rect(self.screen, (24, 31, 56), card, border_radius=6)
            pygame.draw.rect(self.screen, g.color, card, 1, border_radius=6)

            title = self.font_med.render(
                f"{g.name} ({g.algorithm_name})", True, g.color
            )
            self.screen.blit(title, (card.x + 10, card.y + 8))

            lines = [
                f"Time: {st.last_time_ms:.3f} ms (avg {st.avg_time_ms:.3f})",
                f"Expanded: {st.last_nodes_expanded} | Gen: {st.last_nodes_generated}",
                f"Path Len: {st.last_path_length} | Success: {st.success_rate:.0f}%",
                f"Replans: {st.replanning_count} | Stuck: {st.stuck_count}",
            ]
            for li, txt in enumerate(lines):
                ls = self.font_small.render(txt, True, (215, 225, 245))
                self.screen.blit(ls, (card.x + 10, card.y + 30 + li * 17))
            y += 112

        # Controls legend at bottom of sidebar
        controls = [
            "CONTROLS:",
            "Arrows : Move Pac-Man",
            "TAB    : Full Dashboard",
            "V      : Toggle Paths",
            "E      : Export CSV",
            "R      : Restart",
            "ESC    : Main Menu",
        ]
        cy = panel.bottom - len(controls) * 17 - 10
        for ci, c_txt in enumerate(controls):
            col = (255, 225, 100) if ci == 0 else (165, 185, 220)
            cs = self.font_small.render(c_txt, True, col)
            self.screen.blit(cs, (sx + 14, cy + ci * 17))

    def _draw_benchmark(self) -> None:
        if self.benchmark is None:
            return
        if not self.benchmark.completed:
            title = self.font_title.render(
                "RUNNING CONTROLLED BENCHMARK...", True, (255, 225, 80)
            )
            self.screen.blit(title, ((SCREEN_WIDTH - title.get_width()) // 2, 240))

            bar_w = 520
            bar_h = 30
            bx = (SCREEN_WIDTH - bar_w) // 2
            by = 310
            pygame.draw.rect(self.screen, (30, 40, 70), (bx, by, bar_w, bar_h), border_radius=6)
            fill_w = int(bar_w * self.benchmark.progress_ratio)
            if fill_w > 0:
                pygame.draw.rect(self.screen, (0, 220, 255), (bx, by, fill_w, bar_h), border_radius=6)
            pygame.draw.rect(self.screen, (120, 150, 220), (bx, by, bar_w, bar_h), 2, border_radius=6)

            pct = self.font_med.render(
                f"Trial {self.benchmark.current_trial_idx} / {self.benchmark.num_trials}",
                True,
                (240, 244, 255),
            )
            self.screen.blit(pct, ((SCREEN_WIDTH - pct.get_width()) // 2, by + 44))
        else:
            bfs_st = self.benchmark.stats["BFS"]
            astar_st = self.benchmark.stats["A*"]
            extra = (
                f"120 Controlled Trials  |  "
                f"BFS min/max: {bfs_st.safe_min_time_ms:.3f}/{bfs_st.max_time_ms:.3f}ms  |  "
                f"A* min/max: {astar_st.safe_min_time_ms:.3f}/{astar_st.max_time_ms:.3f}ms"
            )
            self.dashboard.draw(
                self.screen,
                self.benchmark.stats,
                title="BENCHMARK MODE (120 TRIALS)",
                subtitle="R: Re-run Benchmark  |  E: Export CSV  |  ESC: Main Menu",
                extra_note=extra,
            )

    def _draw_end_overlay(self, heading: str, color: tuple[int, int, int]) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 10, 20, 185))
        self.screen.blit(overlay, (0, 0))

        box = pygame.Rect((SCREEN_WIDTH - 480) // 2, 230, 480, 210)
        pygame.draw.rect(self.screen, (20, 26, 48), box, border_radius=10)
        pygame.draw.rect(self.screen, color, box, 2, border_radius=10)

        h_surf = self.font_large.render(heading, True, color)
        s_surf = self.font_med.render(
            f"Final Score: {self.pacman.score}", True, (240, 244, 255)
        )
        hint1 = self.font_small.render(
            "Press R to Restart  |  TAB for Performance Dashboard",
            True,
            (185, 200, 235),
        )
        hint2 = self.font_small.render(
            "Press ESC to return to Main Menu", True, (185, 200, 235)
        )

        self.screen.blit(h_surf, (box.centerx - h_surf.get_width() // 2, box.y + 34))
        self.screen.blit(s_surf, (box.centerx - s_surf.get_width() // 2, box.y + 84))
        self.screen.blit(hint1, (box.centerx - hint1.get_width() // 2, box.y + 132))
        self.screen.blit(hint2, (box.centerx - hint2.get_width() // 2, box.y + 160))

    def _draw_toast(self) -> None:
        surf = self.font_med.render(self.toast_message, True, (255, 255, 255))
        rect = surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 28))
        bg = rect.inflate(24, 10)
        pygame.draw.rect(self.screen, (30, 90, 60), bg, border_radius=6)
        pygame.draw.rect(self.screen, (100, 230, 150), bg, 1, border_radius=6)
        self.screen.blit(surf, rect)

    def run(self) -> None:
        """Execute main Pygame loop."""
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
