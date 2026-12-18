# heatmap_service.py
from collections.abc import Callable

from dnsight.components.base import BaseComponent


class HeatmapService:
    @staticmethod
    def build_matrix(
        rows: list[BaseComponent],
        cols: list[BaseComponent],
        value_func: Callable[[BaseComponent, BaseComponent], float | None],
    ) -> tuple[list[str], list[str], list[list[float | None]]]:
        row_names = [c.name for c in rows]
        col_names = [c.name for c in cols]
        matrix = []
        for row in rows:
            row_vals = []
            for col in cols:
                val = value_func(row, col)
                row_vals.append(val)
            matrix.append(row_vals)
        return row_names, col_names, matrix
