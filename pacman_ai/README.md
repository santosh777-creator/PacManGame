# Pac-Man AI: Comparative Pathfinding Algorithms

A complete, playable Pac-Man game built with **Python 3** and **Pygame** that demonstrates and experimentally compares four classic AI search algorithms running simultaneously in the same maze:

- **BFS (Shadow – Red):** Breadth-First Search
- **A\* (Phantom – Cyan):** A-Star Search with Manhattan distance heuristic
- **DFS (Blaze – Orange):** Depth-First Search
- **Hill Climbing (Hunter – Purple):** Steepest-Ascent Hill Climbing with stuck detection and recovery

---

## Project Structure

```text
pacman_ai/
├── main.py                  # Application entry point
├── game.py                  # Game loop, modes, collision detection, UI
├── maze.py                  # Grid-based maze, pellets, neighbor & distance helpers
├── pacman.py                # Player entity with buffered arrow-key movement
├── ghost.py                 # Ghost entity, path following & visualization
├── algorithms/
│   ├── base.py              # SearchResult dataclass & path reconstruction
│   ├── bfs.py               # Breadth-First Search (collections.deque)
│   ├── astar.py             # A* Search (heapq + Manhattan distance)
│   ├── dfs.py               # Depth-First Search (LIFO list stack)
│   └── hill_climbing.py     # Steepest-Ascent Hill Climbing + stuck detection
├── performance/
│   ├── metrics.py           # Live metrics tracker & isolated tracemalloc helper
│   ├── benchmark.py         # Controlled 120-trial fair benchmark runner
│   ├── dashboard.py         # Pygame live table & 4 comparative bar charts
│   └── export_csv.py        # CSV exporter for benchmark & live metrics
├── assets/                  # Generated screenshots & visual assets
├── requirements.txt
└── README.md
```

---

## Installation & Running

1. **Install Python 3.10+** (if not already installed).
2. **Install dependencies:**
   ```bash
   cd pacman_ai
   pip install -r requirements.txt
   ```
3. **Launch the game:**
   ```bash
   python main.py
   ```

---

## Game Modes

1. **Normal Mode (`1`):** Play classic Pac-Man against all four AI ghosts. Collect all pellets to win while avoiding ghosts (3 lives).
2. **AI Visualization Mode (`2`):** Play or watch all four ghosts pursue Pac-Man with their **explored nodes** (translucent tiles) and **calculated paths** (colored lines) rendered live.
3. **Benchmark Mode (`3`):** Runs **120 controlled trials** across varied start and target positions in the exact same maze. Each algorithm runs independently from identical conditions, displays a full comparison dashboard, and automatically exports `pacman_algorithm_benchmark.csv`.

### Controls

| Key | Action |
| --- | --- |
| `Arrow Keys` | Move Pac-Man |
| `TAB` | Toggle Live Performance Dashboard |
| `V` | Toggle Path & Explored Node Visualization |
| `E` | Export Metrics to CSV |
| `R` | Restart Current Mode |
| `ESC` | Return to Main Menu |

---

## How Each Algorithm Works

### 1. Breadth-First Search (BFS) – Shadow (Red)
- Uses a FIFO queue (`collections.deque`) to explore the maze level by level.
- Tracks visited tiles and parent pointers.
- **Guarantee:** Always finds the **shortest path** in an unweighted grid, but expands many nodes in all directions.

### 2. A\* Search – Phantom (Cyan)
- Uses a min-heap priority queue (`heapq`) ordered by $f(n) = g(n) + h(n)$, where $g(n)$ is the step cost from start and $h(n)$ is the Manhattan distance to Pac-Man.
- **Guarantee:** Finds the **optimal shortest path** while expanding significantly fewer nodes than BFS because the admissible heuristic guides the search toward Pac-Man.

### 3. Depth-First Search (DFS) – Blaze (Orange)
- Uses a LIFO stack (`list`) to dive deep along one branch before backtracking.
- **Behavior:** Finds a valid path when one exists, but **does not guarantee the shortest path** and frequently takes long, winding detours.

### 4. Steepest-Ascent Hill Climbing – Hunter (Purple)
- Evaluates all valid unvisited neighbors and greedily moves to the one with the strictly lowest Manhattan distance to Pac-Man.
- **Limitation & Stuck Detection:** When no neighbor improves the heuristic (a **local minimum**, **plateau**, or **dead end**), basic Hill Climbing gets stuck (`stuck=True`, `success=False`). In live gameplay, a recovery step is triggered and counted in `Stuck Count` so Hunter can continue moving without silently turning into A\*.

---

## Performance Measurement System

Every search measures eight consistent metrics:
1. **Execution Time (ms):** Measured strictly around the search logic using `time.perf_counter()` (excluding rendering and `tracemalloc` overhead).
2. **Nodes Expanded:** Nodes popped from the frontier / processed.
3. **Nodes Generated:** Neighboring nodes considered or inserted into the frontier.
4. **Path Length:** Number of steps from start to target.
5. **Memory Usage (bytes):** Peak memory allocated during an isolated `tracemalloc` run.
6. **Success Rate (%):** Percentage of searches that reach the target.
7. **Replanning Count:** Number of times the algorithm runs.
8. **Stuck Count:** Number of times an algorithm fails to make progress or requires recovery.
