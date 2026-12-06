"""Maze representation, rendering, and grid utilities for Pac-Man AI."""

from __future__ import annotations

import pygame
from typing import List, Tuple, Set

# Tile legend:
# '#' = Wall
# '.' = Pellet (walkable)
# 'o' = Power Pellet (walkable, bonus points)
# ' ' = Empty corridor (walkable)
# 'P' = Pac-Man spawn (walkable)
# 'G' = Ghost spawn (walkable)

DEFAULT_MAZE_LAYOUT = [
    "#####################",
    "#.........#.........#",
    "#.###.###.#.###.###.#",
    "#o###.###.#.###.###o#",
    "#...................#",
    "#.###.#.#####.#.###.#",
    "#.....#...#...#.....#",
    "#####.### # ###.#####",
    "    #.#       #.#    ",
    "#####.# ## ## #.#####",
    "#.........G.........#",
    "#####.# ##### #.#####",
    "    #.#  G G  #.#    ",
    "#####.# ##G## #.#####",
    "#.........#.........#",
    "#.###.###.#.###.###.#",
    "#o..#.....P.....#..o#",
    "###.#.#.#####.#.#.###",
    "#.....#...#...#.....#",
    "#.#######.#.#######.#",
    "#...................#",
    "#####################",
]


class Maze:
    """Grid-based Pac-Man maze with walls, pellets, and pathfinding helpers."""

    WALL = "#"
    PELLET = "."
    POWER_PELLET = "o"
    EMPTY = " "

    def __init__(self, layout: List[str] | None = None, tile_size: int = 28) -> None:
        self.raw_layout = layout if layout is not None else DEFAULT_MAZE_LAYOUT
        self.tile_size = tile_size
        self.rows = len(self.raw_layout)
        self.cols = len(self.raw_layout[0])
        self.width = self.cols * self.tile_size
        self.height = self.rows * self.tile_size

        self.grid: List[List[str]] = []
        self.pellets: Set[Tuple[int, int]] = set()
        self.power_pellets: Set[Tuple[int, int]] = set()
        self.pacman_spawn: Tuple[int, int] = (16, 10)
        self.ghost_spawns: List[Tuple[int, int]] = []
        self.walkable_tiles: List[Tuple[int, int]] = []

        self.reset()

    def reset(self) -> None:
        """Reset pellets and grid state to initial maze layout."""
        self.grid = []
        self.pellets.clear()
        self.power_pellets.clear()
        self.ghost_spawns.clear()
        self.walkable_tiles.clear()

        for r, row_str in enumerate(self.raw_layout):
            row_cells: List[str] = []
            for c, ch in enumerate(row_str):
                if ch == self.WALL:
                    row_cells.append(self.WALL)
                else:
                    row_cells.append(self.EMPTY)
                    # Note: outer void spaces on rows 8 and 12 outside walls are not reachable
                    # Only include tiles inside the outer wall bounds or connected corridors
                    if ch == self.PELLET:
                        self.pellets.add((r, c))
                    elif ch == self.POWER_PELLET:
                        self.power_pellets.add((r, c))
                    elif ch == "P":
                        self.pacman_spawn = (r, c)
                    elif ch == "G":
                        self.ghost_spawns.append((r, c))
            self.grid.append(row_cells)

        # Fallback if fewer than 4 ghost spawns defined
        while len(self.ghost_spawns) < 4:
            self.ghost_spawns.append((10, 10))

        # Populate reachable walkable tiles via flood-fill from pacman_spawn
        visited: Set[Tuple[int, int]] = {self.pacman_spawn}
        queue = [self.pacman_spawn]
        while queue:
            curr = queue.pop(0)
            self.walkable_tiles.append(curr)
            for nxt in self.get_neighbors(curr):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)

    def in_bounds(self, pos: Tuple[int, int]) -> bool:
        r, c = pos
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_wall(self, pos: Tuple[int, int]) -> bool:
        r, c = pos
        if not self.in_bounds(pos):
            return True
        return self.grid[r][c] == self.WALL

    def is_walkable(self, pos: Tuple[int, int]) -> bool:
        return self.in_bounds(pos) and not self.is_wall(pos)

    def get_neighbors(self, pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Return valid walkable 4-directional neighbors in (Up, Right, Down, Left) order."""
        r, c = pos
        candidates = [
            (r - 1, c),  # Up
            (r, c + 1),  # Right
            (r + 1, c),  # Down
            (r, c - 1),  # Left
        ]
        return [nxt for nxt in candidates if self.is_walkable(nxt)]

    @staticmethod
    def manhattan_distance(a: Tuple[int, int], b: Tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def tile_to_pixel_center(
        self, pos: Tuple[int, int], offset_x: int = 0, offset_y: int = 0
    ) -> Tuple[float, float]:
        r, c = pos
        x = offset_x + c * self.tile_size + self.tile_size / 2.0
        y = offset_y + r * self.tile_size + self.tile_size / 2.0
        return (x, y)

    def pixel_to_tile(
        self, px: float, py: float, offset_x: int = 0, offset_y: int = 0
    ) -> Tuple[int, int]:
        c = int((px - offset_x) // self.tile_size)
        r = int((py - offset_y) // self.tile_size)
        return (r, c)

    def remaining_pellets(self) -> int:
        return len(self.pellets) + len(self.power_pellets)

    def consume_pellet(self, pos: Tuple[int, int]) -> int:
        """Consume pellet at pos if present. Returns points earned (10 or 50, else 0)."""
        if pos in self.pellets:
            self.pellets.remove(pos)
            return 10
        if pos in self.power_pellets:
            self.power_pellets.remove(pos)
            return 50
        return 0

    def draw(
        self,
        surface: pygame.Surface,
        offset_x: int = 0,
        offset_y: int = 0,
        pulse_tick: int = 0,
    ) -> None:
        """Render maze walls and remaining pellets."""
        ts = self.tile_size
        wall_fill = (20, 32, 96)
        wall_border = (56, 110, 245)

        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c] == self.WALL:
                    rect = pygame.Rect(
                        offset_x + c * ts, offset_y + r * ts, ts, ts
                    )
                    pygame.draw.rect(surface, wall_fill, rect)
                    pygame.draw.rect(surface, wall_border, rect, 1)

        # Draw standard pellets
        pellet_color = (255, 215, 170)
        for r, c in self.pellets:
            cx, cy = self.tile_to_pixel_center((r, c), offset_x, offset_y)
            pygame.draw.circle(surface, pellet_color, (int(cx), int(cy)), 3)

        # Draw power pellets with subtle pulse
        power_radius = 6 if (pulse_tick // 15) % 2 == 0 else 5
        power_color = (255, 240, 130)
        for r, c in self.power_pellets:
            cx, cy = self.tile_to_pixel_center((r, c), offset_x, offset_y)
            pygame.draw.circle(surface, power_color, (int(cx), int(cy)), power_radius)
