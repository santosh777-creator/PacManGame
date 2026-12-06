"""Pac-Man player entity with smooth tile-to-tile movement and animation."""

from __future__ import annotations

import math
import pygame
from typing import Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from maze import Maze

DIR_NONE = (0, 0)
DIR_UP = (-1, 0)
DIR_DOWN = (1, 0)
DIR_LEFT = (0, -1)
DIR_RIGHT = (0, 1)


class PacMan:
    """Player-controlled Pac-Man with buffered directional input and smooth movement."""

    def __init__(self, maze: Maze, speed_tiles_per_sec: float = 5.5) -> None:
        self.maze = maze
        self.speed = speed_tiles_per_sec
        self.lives = 3
        self.score = 0

        self.tile: Tuple[int, int] = maze.pacman_spawn
        self.target_tile: Tuple[int, int] = maze.pacman_spawn
        self.progress: float = 0.0  # 0.0 to 1.0 between tile and target_tile
        self.direction: Tuple[int, int] = DIR_NONE
        self.next_direction: Tuple[int, int] = DIR_NONE
        self.facing_direction: Tuple[int, int] = DIR_RIGHT

        self.anim_timer: float = 0.0
        self.invulnerable_timer: float = 0.0

    def reset_position(self) -> None:
        """Reset Pac-Man to spawn tile without resetting score or lives."""
        self.tile = self.maze.pacman_spawn
        self.target_tile = self.maze.pacman_spawn
        self.progress = 0.0
        self.direction = DIR_NONE
        self.next_direction = DIR_NONE
        self.facing_direction = DIR_RIGHT
        self.invulnerable_timer = 1.5

    def reset_full(self) -> None:
        """Reset score, lives, and position for a new game."""
        self.lives = 3
        self.score = 0
        self.reset_position()
        self.invulnerable_timer = 0.0

    def set_desired_direction(self, direction: Tuple[int, int]) -> None:
        """Buffer the player's desired movement direction."""
        self.next_direction = direction
        if self.direction == DIR_NONE:
            self.facing_direction = direction

    def _can_move(self, from_tile: Tuple[int, int], direction: Tuple[int, int]) -> bool:
        if direction == DIR_NONE:
            return False
        nxt = (from_tile[0] + direction[0], from_tile[1] + direction[1])
        return self.maze.is_walkable(nxt)

    def update(self, dt: float) -> Tuple[bool, int]:
        """
        Update Pac-Man's position and animation.
        Returns (tile_changed, points_earned).
        """
        self.anim_timer += dt
        if self.invulnerable_timer > 0.0:
            self.invulnerable_timer = max(0.0, self.invulnerable_timer - dt)

        tile_changed = False
        points = 0

        # If currently stationary at a tile center, try starting movement
        if self.direction == DIR_NONE:
            if self._can_move(self.tile, self.next_direction):
                self.direction = self.next_direction
                self.facing_direction = self.direction
                self.target_tile = (
                    self.tile[0] + self.direction[0],
                    self.tile[1] + self.direction[1],
                )
                self.progress = 0.0
            else:
                return (False, 0)

        # Allow instant 180-degree reversal mid-corridor
        if (
            self.next_direction != DIR_NONE
            and self.next_direction == (-self.direction[0], -self.direction[1])
            and self.progress > 0.0
        ):
            self.tile, self.target_tile = self.target_tile, self.tile
            self.progress = 1.0 - self.progress
            self.direction = self.next_direction
            self.facing_direction = self.direction

        # Advance along current edge
        self.progress += self.speed * dt

        while self.progress >= 1.0:
            self.progress -= 1.0
            self.tile = self.target_tile
            tile_changed = True
            points += self.maze.consume_pellet(self.tile)

            # Decide next direction at tile center
            if self._can_move(self.tile, self.next_direction):
                self.direction = self.next_direction
                self.facing_direction = self.direction
            elif not self._can_move(self.tile, self.direction):
                self.direction = DIR_NONE
                self.target_tile = self.tile
                self.progress = 0.0
                break

            self.target_tile = (
                self.tile[0] + self.direction[0],
                self.tile[1] + self.direction[1],
            )

        self.score += points
        return (tile_changed, points)

    def get_pixel_center(
        self, offset_x: int = 0, offset_y: int = 0
    ) -> Tuple[float, float]:
        """Return interpolated pixel center for smooth rendering."""
        x1, y1 = self.maze.tile_to_pixel_center(self.tile, offset_x, offset_y)
        x2, y2 = self.maze.tile_to_pixel_center(self.target_tile, offset_x, offset_y)
        x = x1 + (x2 - x1) * self.progress
        y = y1 + (y2 - y1) * self.progress
        return (x, y)

    def draw(
        self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0
    ) -> None:
        """Draw Pac-Man with animated chomping mouth."""
        # Blink during brief post-hit invulnerability
        if self.invulnerable_timer > 0.0 and int(self.invulnerable_timer * 10) % 2 == 0:
            return

        cx, cy = self.get_pixel_center(offset_x, offset_y)
        radius = int(self.maze.tile_size * 0.42)

        # Mouth angle oscillates between 5 deg and 42 deg
        mouth_deg = 22.0 + 18.0 * math.sin(self.anim_timer * 14.0)
        if self.direction == DIR_NONE:
            mouth_deg = 18.0

        # Base angle in degrees (pygame y-axis points down)
        angle_map = {
            DIR_RIGHT: 0.0,
            DIR_DOWN: 90.0,
            DIR_LEFT: 180.0,
            DIR_UP: 270.0,
        }
        base_deg = angle_map.get(self.facing_direction, 0.0)

        # Draw filled Pac-Man wedge polygon
        num_steps = 24
        start_deg = base_deg + mouth_deg
        end_deg = base_deg + 360.0 - mouth_deg
        points = [(cx, cy)]
        for i in range(num_steps + 1):
            deg = start_deg + (end_deg - start_deg) * (i / num_steps)
            rad = math.radians(deg)
            px = cx + radius * math.cos(rad)
            py = cy + radius * math.sin(rad)
            points.append((px, py))

        pygame.draw.polygon(surface, (255, 225, 0), points)
