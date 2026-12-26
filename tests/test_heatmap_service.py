"""Тесты для HeatmapService (dnsight/services/heatmap_service.py)."""

import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.services.heatmap_service import HeatmapService


def _make_component(name):
    c = MagicMock()
    c.name = name
    return c


class TestBuildMatrix:
    """Тесты build_matrix."""

    def test_basic_matrix(self):
        rows = [_make_component("R1"), _make_component("R2")]
        cols = [_make_component("C1"), _make_component("C2"), _make_component("C3")]
        row_names, col_names, matrix = HeatmapService.build_matrix(
            rows, cols, lambda r, c: 1.0
        )
        assert row_names == ["R1", "R2"]
        assert col_names == ["C1", "C2", "C3"]
        assert matrix == [[1.0, 1.0, 1.0], [1.0, 1.0, 1.0]]

    def test_value_func_receives_correct_args(self):
        rows = [_make_component("R1")]
        cols = [_make_component("C1"), _make_component("C2")]
        calls = []

        def value_func(r, c):
            calls.append((r.name, c.name))
            return len(r.name) + len(c.name)

        _row_names, _col_names, matrix = HeatmapService.build_matrix(
            rows, cols, value_func
        )
        assert calls == [("R1", "C1"), ("R1", "C2")]
        assert matrix == [[4, 4]]

    def test_none_values_preserved(self):
        rows = [_make_component("R1")]
        cols = [_make_component("C1"), _make_component("C2")]
        _, _, matrix = HeatmapService.build_matrix(
            rows, cols, lambda r, c: None if c.name == "C2" else 1.0
        )
        assert matrix == [[1.0, None]]

    def test_empty_rows(self):
        row_names, col_names, matrix = HeatmapService.build_matrix(
            [], [_make_component("C1")], lambda r, c: 1.0
        )
        assert row_names == []
        assert col_names == ["C1"]
        assert matrix == []

    def test_empty_cols(self):
        row_names, col_names, matrix = HeatmapService.build_matrix(
            [_make_component("R1")], [], lambda r, c: 1.0
        )
        assert row_names == ["R1"]
        assert col_names == []
        assert matrix == [[]]

    def test_matrix_dimensions(self):
        rows = [_make_component(f"R{i}") for i in range(3)]
        cols = [_make_component(f"C{i}") for i in range(4)]
        _, _, matrix = HeatmapService.build_matrix(rows, cols, lambda r, c: 1.0)
        assert len(matrix) == 3
        assert all(len(row) == 4 for row in matrix)
