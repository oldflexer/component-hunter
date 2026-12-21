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

    def test_single_row_single_col(self):
        rows = [_make_component("OnlyRow")]
        cols = [_make_component("OnlyCol")]
        row_names, col_names, matrix = HeatmapService.build_matrix(
            rows, cols, lambda r, c: 42.0
        )
        assert row_names == ["OnlyRow"]
        assert col_names == ["OnlyCol"]
        assert matrix == [[42.0]]

    def test_value_func_returns_none_for_all(self):
        rows = [_make_component("R1"), _make_component("R2")]
        cols = [_make_component("C1")]
        _, _, matrix = HeatmapService.build_matrix(
            rows, cols, lambda r, c: None
        )
        assert matrix == [[None], [None]]

    def test_value_func_returns_various_types(self):
        rows = [_make_component("R1")]
        cols = [_make_component("C1"), _make_component("C2")]
        _, _, matrix = HeatmapService.build_matrix(
            rows, cols, lambda r, c: 3.14 if c.name == "C1" else None
        )
        assert matrix == [[3.14, None]]

    def test_large_matrix(self):
        rows = [_make_component(f"R{i}") for i in range(100)]
        cols = [_make_component(f"C{i}") for i in range(100)]
        _, _, matrix = HeatmapService.build_matrix(
            rows, cols, lambda r, c: float(i := 0) or 1.0
        )
        assert len(matrix) == 100
        assert all(len(row) == 100 for row in matrix)
        assert all(all(v == 1.0 for v in row) for row in matrix)

    def test_row_col_names_match_component_names(self):
        rows = [_make_component("Alpha"), _make_component("Beta")]
        cols = [_make_component("Gamma"), _make_component("Delta")]
        row_names, col_names, _ = HeatmapService.build_matrix(
            rows, cols, lambda r, c: 0.0
        )
        assert row_names == ["Alpha", "Beta"]
        assert col_names == ["Gamma", "Delta"]

    def test_value_func_called_exactly_once_per_pair(self):
        rows = [_make_component("R1"), _make_component("R2")]
        cols = [_make_component("C1"), _make_component("C2")]
        call_count = 0

        def counting_func(r, c):
            nonlocal call_count
            call_count += 1
            return 1.0

        HeatmapService.build_matrix(rows, cols, counting_func)
        assert call_count == 4  # 2 rows * 2 cols
