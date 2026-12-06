"""Entry point for Pac-Man AI Comparative Pathfinding application."""

from __future__ import annotations

import os
import sys

# Ensure pacman_ai directory is on sys.path regardless of working directory
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from game import PacManAIGame


def main() -> None:
    game = PacManAIGame()
    game.run()


if __name__ == "__main__":
    main()
