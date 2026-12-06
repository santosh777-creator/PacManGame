"""Live Performance Dashboard and Benchmark Results Renderer using Pygame."""

from __future__ import annotations

import pygame
from typing import Dict, List, Optional, Tuple

from performance.metrics import ALGORITHM_ORDER, AlgorithmStats

ALGO_COLORS: Dict[str, Tuple[int, int, int]] = {
    "BFS": (255, 65, 65),
    "A*": (0, 225, 255),
    "DFS": (255, 165, 0),
    "Hill Climbing": (185, 85, 255),
}


class PerformanceDashboard:
    """Draws the 8-metric comparison table and 4 comparative bar charts."""

    def __init__(self) -> None:
        self._fonts_ready = False
        self.font_title: Optional[pygame.font.Font] = None
        self.font_header: Optional[pygame.font.Font] = None
        self.font_cell: Optional[pygame.font.Font] = None
        self.font_small: Optional[pygame.font.Font] = None

    def _ensure_fonts(self) -> None:
        if not self._fonts_ready:
            self.font_title = pygame.font.SysFont("consolas", 22, bold=True)
            self.font_header = pygame.font.SysFont("consolas", 15, bold=True)
            self.font_cell = pygame.font.SysFont("consolas", 14)
            self.font_small = pygame.font.SysFont("consolas", 12)
            self._fonts_ready = True

    def draw(
        self,
        surface: pygame.Surface,
        stats: Dict[str, AlgorithmStats],
        title: str = "LIVE AI PERFORMANCE DASHBOARD",
        subtitle: str = "Press TAB to return  |  Press E to export CSV",
        extra_note: str = "",
    ) -> None:
        """Render full-screen or overlay dashboard with table and 4 bar charts."""
        self._ensure_fonts()
        w, h = surface.get_size()

        # Dark backdrop
        backdrop = pygame.Surface((w, h), pygame.SRCALPHA)
        backdrop.fill((10, 14, 26, 240))
        surface.blit(backdrop, (0, 0))

        margin = 28
        panel_rect = pygame.Rect(margin, margin, w - 2 * margin, h - 2 * margin)
        pygame.draw.rect(surface, (18, 24, 42), panel_rect, border_radius=10)
        pygame.draw.rect(surface, (70, 110, 210), panel_rect, 2, border_radius=10)

        # Title & Subtitle
        title_surf = self.font_title.render(title, True, (255, 225, 80))
        surface.blit(title_surf, (panel_rect.x + 20, panel_rect.y + 14))

        sub_surf = self.font_small.render(subtitle, True, (180, 195, 230))
        surface.blit(
            sub_surf,
            (panel_rect.right - sub_surf.get_width() - 20, panel_rect.y + 20),
        )

        if extra_note:
            note_surf = self.font_small.render(extra_note, True, (130, 230, 160))
            surface.blit(note_surf, (panel_rect.x + 20, panel_rect.y + 42))

        # --- Comparison Table ---
        table_x = panel_rect.x + 20
        table_y = panel_rect.y + 66
        table_w = panel_rect.width - 40
        row_h = 26

        col_widths = [
            int(table_w * 0.28),
            int(table_w * 0.18),
            int(table_w * 0.18),
            int(table_w * 0.18),
            int(table_w * 0.18),
        ]

        headers = ["Metric", "BFS", "A*", "DFS", "Hill Climbing"]
        self._draw_table_row(
            surface,
            table_x,
            table_y,
            col_widths,
            row_h,
            headers,
            is_header=True,
        )

        rows_data = [
            (
                "Execution Time (ms)",
                [f"{stats[a].avg_time_ms:.4f}" for a in ALGORITHM_ORDER],
            ),
            (
                "Nodes Expanded",
                [f"{stats[a].avg_nodes_expanded:.1f}" for a in ALGORITHM_ORDER],
            ),
            (
                "Nodes Generated",
                [f"{stats[a].avg_nodes_generated:.1f}" for a in ALGORITHM_ORDER],
            ),
            (
                "Path Length",
                [f"{stats[a].avg_path_length:.1f}" for a in ALGORITHM_ORDER],
            ),
            (
                "Memory Usage (B)",
                [f"{stats[a].avg_memory_bytes:.0f}" for a in ALGORITHM_ORDER],
            ),
            (
                "Success Rate (%)",
                [f"{stats[a].success_rate:.1f}%" for a in ALGORITHM_ORDER],
            ),
            (
                "Replanning Count",
                [f"{stats[a].replanning_count}" for a in ALGORITHM_ORDER],
            ),
            (
                "Stuck Count",
                [f"{stats[a].stuck_count}" for a in ALGORITHM_ORDER],
            ),
        ]

        for idx, (metric_label, values) in enumerate(rows_data):
            ry = table_y + (idx + 1) * row_h
            self._draw_table_row(
                surface,
                table_x,
                ry,
                col_widths,
                row_h,
                [metric_label] + values,
                is_header=False,
                alt=(idx % 2 == 1),
            )

        # --- 4 Comparative Bar Charts ---
        charts_top = table_y + (len(rows_data) + 1) * row_h + 18
        charts_h = panel_rect.bottom - charts_top - 16
        gap = 16
        chart_w = (table_w - gap * 3) // 4

        chart_specs = [
            (
                "Avg Exec Time (ms)",
                [stats[a].avg_time_ms for a in ALGORITHM_ORDER],
                "{:.3f}",
            ),
            (
                "Avg Nodes Expanded",
                [stats[a].avg_nodes_expanded for a in ALGORITHM_ORDER],
                "{:.1f}",
            ),
            (
                "Avg Path Length",
                [stats[a].avg_path_length for a in ALGORITHM_ORDER],
                "{:.1f}",
            ),
            (
                "Success Rate (%)",
                [stats[a].success_rate for a in ALGORITHM_ORDER],
                "{:.0f}%",
                100.0,
            ),
        ]

        for i, spec in enumerate(chart_specs):
            cx = table_x + i * (chart_w + gap)
            fixed_max = spec[3] if len(spec) > 3 else None
            self._draw_bar_chart(
                surface,
                pygame.Rect(cx, charts_top, chart_w, charts_h),
                spec[0],
                spec[1],
                spec[2],
                fixed_max=fixed_max,
            )

    def _draw_table_row(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        col_widths: List[int],
        row_h: int,
        cells: List[str],
        is_header: bool = False,
        alt: bool = False,
    ) -> None:
        total_w = sum(col_widths)
        bg = (36, 48, 84) if is_header else ((24, 31, 54) if alt else (20, 26, 46))
        pygame.draw.rect(surface, bg, (x, y, total_w, row_h))
        pygame.draw.rect(surface, (52, 68, 110), (x, y, total_w, row_h), 1)

        cur_x = x
        for i, text in enumerate(cells):
            font = self.font_header if is_header else self.font_cell
            color = (240, 244, 255)
            if is_header and i > 0:
                color = ALGO_COLORS.get(text, (255, 255, 255))
            elif not is_header and i == 0:
                color = (195, 210, 240)

            surf = font.render(text, True, color)
            tx = cur_x + 10 if i == 0 else cur_x + (col_widths[i] - surf.get_width()) // 2
            ty = y + (row_h - surf.get_height()) // 2
            surface.blit(surf, (tx, ty))
            cur_x += col_widths[i]

    def _draw_bar_chart(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        title: str,
        values: List[float],
        fmt: str,
        fixed_max: Optional[float] = None,
    ) -> None:
        pygame.draw.rect(surface, (14, 19, 35), rect, border_radius=6)
        pygame.draw.rect(surface, (48, 66, 110), rect, 1, border_radius=6)

        title_surf = self.font_header.render(title, True, (220, 230, 250))
        surface.blit(
            title_surf,
            (rect.x + (rect.width - title_surf.get_width()) // 2, rect.y + 8),
        )

        plot_top = rect.y + 34
        plot_bottom = rect.bottom - 28
        plot_h = max(20, plot_bottom - plot_top)
        max_val = fixed_max if fixed_max is not None else max(values + [1e-6])
        if max_val <= 0:
            max_val = 1.0

        bar_area_w = rect.width - 24
        slot_w = bar_area_w // 4
        bar_w = max(14, int(slot_w * 0.58))

        short_names = ["BFS", "A*", "DFS", "HC"]
        for i, algo in enumerate(ALGORITHM_ORDER):
            val = values[i]
            ratio = min(1.0, max(0.0, val / max_val))
            bar_h = int(ratio * (plot_h - 18))
            bx = rect.x + 12 + i * slot_w + (slot_w - bar_w) // 2
            by = plot_bottom - bar_h

            color = ALGO_COLORS[algo]
            if bar_h > 0:
                pygame.draw.rect(
                    surface,
                    color,
                    (bx, by, bar_w, bar_h),
                    border_top_left_radius=3,
                    border_top_right_radius=3,
                )

            val_str = fmt.format(val)
            val_surf = self.font_small.render(val_str, True, (235, 240, 255))
            surface.blit(
                val_surf,
                (bx + (bar_w - val_surf.get_width()) // 2, max(plot_top, by - 16)),
            )

            lbl_surf = self.font_small.render(short_names[i], True, color)
            surface.blit(
                lbl_surf,
                (bx + (bar_w - lbl_surf.get_width()) // 2, plot_bottom + 6),
            )
