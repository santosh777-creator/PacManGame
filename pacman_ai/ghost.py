"""AI-controlled Ghost entity with pathfinding, visualization, and smooth movement."""

from __future__ import annotations

import pygame
from typing import Callable, List, Optional, Tuple, TYPE_CHECKING

from algorithms.base import GridPos, SearchResult

if TYPE_CHECKING:
    from maze import Maze
    from performance.metrics import MetricsTracker


class Ghost:
    """An AI ghost pursuing Pac-Man using an assigned pathfinding algorithm."""

    def __init__(
        self,
        name: str,
        algorithm_name: str,
        color: Tuple[int, int, int],
        spawn_tile: GridPos,
        search_fn: Callable[..., SearchResult],
        maze: Maze,
        speed_tiles_per_sec: float = 4.2,
        is_hill_climbing: bool = False,
    ) -> None:
        self.name = name
        self.algorithm_name = algorithm_name
        self.color = color
        self.spawn_tile = spawn_tile
        self.search_fn = search_fn
        self.maze = maze
        self.speed = speed_tiles_per_sec
        self.is_hill_climbing = is_hill_climbing

        self.tile: GridPos = spawn_tile
        self.target_tile: GridPos = spawn_tile
        self.progress: float = 0.0
        self.direction: Tuple[int, int] = (0, 0)

        self.current_path: List[GridPos] = []
        self.path_index: int = 0
        self.explored_nodes: List[GridPos] = []
        self.last_result: Optional[SearchResult] = None
        self.stuck_flash_timer: float = 0.0
        self.needs_replan: bool = True

    def reset_position(self) -> None:
        """Reset ghost to its spawn tile and clear current path."""
        self.tile = self.spawn_tile
        self.target_tile = self.spawn_tile
        self.progress = 0.0
        self.direction = (0, 0)
        self.current_path = []
        self.path_index = 0
        self.explored_nodes = []
        self.stuck_flash_timer = 0.0
        self.needs_replan = True

    def plan_path(
        self,
        goal_tile: GridPos,
        metrics: Optional[MetricsTracker] = None,
        measure_memory: bool = True,
    ) -> SearchResult:
        """Run the ghost's assigned pathfinding algorithm toward goal_tile."""
        if self.is_hill_climbing:
            result = self.search_fn(self.maze, self.tile, goal_tile, allow_recovery=True)
        else:
            result = self.search_fn(self.maze, self.tile, goal_tile)

        if measure_memory and metrics is not None:
            if self.is_hill_climbing:
                result.memory_bytes = metrics.measure_memory(
                    self.search_fn, self.maze, self.tile, goal_tile, False
                )
            else:
                result.memory_bytes = metrics.measure_memory(
                    self.search_fn, self.maze, self.tile, goal_tile
                )

        if metrics is not None:
            metrics.record_live_search(result)

        self.last_result = result
        self.explored_nodes = result.explored
        self.current_path = result.path
        self.path_index = 1 if len(self.current_path) > 1 else 0
        self.needs_replan = False

        if result.stuck:
            self.stuck_flash_timer = 1.0

        # If currently stationary at a tile center, start moving along the new path
        if self.target_tile == self.tile and self.path_index < len(self.current_path):
            nxt = self.current_path[self.path_index]
            if self.maze.is_walkable(nxt):
                self.target_tile = nxt
                self.direction = (nxt[0] - self.tile[0], nxt[1] - self.tile[1])
                self.progress = 0.0

        return result

    def update(
        self,
        dt: float,
        pacman_tile: GridPos,
        metrics: Optional[MetricsTracker] = None,
    ) -> None:
        """Advance ghost smoothly along its planned path, replanning when needed."""
        if self.stuck_flash_timer > 0.0:
            self.stuck_flash_timer = max(0.0, self.stuck_flash_timer - dt)

        # If stationary, plan if needed
        if self.target_tile == self.tile:
            if self.needs_replan or self.path_index >= len(self.current_path):
                self.plan_path(pacman_tile, metrics=metrics)
            if self.target_tile == self.tile:
                return

        self.progress += self.speed * dt

        while self.progress >= 1.0:
            self.progress -= 1.0
            self.tile = self.target_tile

            # Replan if flagged (e.g. Pac-Man moved) or path exhausted
            if self.needs_replan or self.path_index + 1 >= len(self.current_path):
                self.target_tile = self.tile
                self.progress = 0.0
                self.plan_path(pacman_tile, metrics=metrics)
                break

            self.path_index += 1
            nxt = self.current_path[self.path_index]
            if self.maze.is_walkable(nxt):
                self.target_tile = nxt
                self.direction = (nxt[0] - self.tile[0], nxt[1] - self.tile[1])
            else:
                self.target_tile = self.tile
                self.progress = 0.0
                self.needs_replan = True
                break

    def get_pixel_center(
        self, offset_x: int = 0, offset_y: int = 0
    ) -> Tuple[float, float]:
        """Return interpolated pixel center for smooth rendering."""
        x1, y1 = self.maze.tile_to_pixel_center(self.tile, offset_x, offset_y)
        x2, y2 = self.maze.tile_to_pixel_center(self.target_tile, offset_x, offset_y)
        x = x1 + (x2 - x1) * self.progress
        y = y1 + (y2 - y1) * self.progress
        return (x, y)

    def draw_visualization(
        self,
        surface: pygame.Surface,
        offset_x: int = 0,
        offset_y: int = 0,
        layer_index: int = 0,
    ) -> None:
        """Draw explored nodes (translucent) and calculated path (solid line + nodes)."""
        ts = self.maze.tile_size

        # 1. Explored nodes as translucent tinted squares
        if self.explored_nodes:
            overlay = pygame.Surface((ts - 4, ts - 4), pygame.SRCALPHA)
            overlay.fill((*self.color, 42))
            for r, c in self.explored_nodes:
                surface.blit(
                    overlay,
                    (offset_x + c * ts + 2, offset_y + r * ts + 2),
                )

        # 2. Planned path as connected line with slight per-ghost offset so overlapping paths stay visible
        if len(self.current_path) >= 2:
            shift = (layer_index - 1.5) * 2.5
            pts = []
            for pos in self.current_path:
                px, py = self.maze.tile_to_pixel_center(pos, offset_x, offset_y)
                pts.append((px + shift, py + shift))
            pygame.draw.lines(surface, self.color, False, pts, 3)
            # Small dot at goal/end of planned path
            end_x, end_y = pts[-1]
            pygame.draw.circle(surface, self.color, (int(end_x), int(end_y)), 4)

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        offset_x: int = 0,
        offset_y: int = 0,
    ) -> None:
        """Draw classic ghost silhouette, eyes, and algorithm label above it."""
        cx, cy = self.get_pixel_center(offset_x, offset_y)
        r = int(self.maze.tile_size * 0.40)

        # Head (semicircle) + body (rect) + wavy skirt
        head_center = (int(cx), int(cy - r * 0.15))
        pygame.draw.circle(surface, self.color, head_center, r)
        body_rect = pygame.Rect(int(cx - r), int(cy - r * 0.15), r * 2, int(r * 0.95))
        pygame.draw.rect(surface, self.color, body_rect)

        # Skirt scallops
        scallop_r = max(2, r // 3)
        base_y = int(cy + r * 0.80)
        for i in range(3):
            sx = int(cx - r + scallop_r + i * scallop_r * 2)
            pygame.draw.circle(surface, self.color, (sx, base_y), scallop_r)

        # Eyes
        eye_offset_x = int(r * 0.36)
        eye_y = int(cy - r * 0.2)
        eye_r = max(3, int(r * 0.26))
        pupil_r = max(2, int(eye_r * 0.55))
        dx, dy = self.direction
        pupil_shift_x = dy * 2  # col delta -> x
        pupil_shift_y = dx * 2  # row delta -> y

        for sign in (-1, 1):
            ex = int(cx + sign * eye_offset_x)
            pygame.draw.circle(surface, (255, 255, 255), (ex, eye_y), eye_r)
            pygame.draw.circle(
                surface,
                (20, 30, 90),
                (ex + pupil_shift_x, eye_y + pupil_shift_y),
                pupil_r,
            )

        # Algorithm label above ghost
        label_text = self.algorithm_name
        if self.stuck_flash_timer > 0.0:
            label_text = f"{self.algorithm_name} [STUCK]"
        text_surf = font.render(label_text, True, (255, 255, 255))
        bg_rect = text_surf.get_rect(center=(int(cx), int(cy - r - 9)))
        bg_rect.inflate_ip(6, 2)
        bg_surf = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
        bg_surf.fill((10, 14, 28, 190))
        surface.blit(bg_surf, bg_rect.topleft)
        surface.blit(text_surf, text_surf.get_rect(center=bg_rect.center))
