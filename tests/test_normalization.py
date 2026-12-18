"""
Тесты для модуля нормализации (dnsight/calculators/normalization.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.calculators.normalization import (
    extract_lan_speed,
    extract_number,
    extract_pcie_version,
    find_key_contains,
    get_spec_value,
    norm_categorical,
    norm_inverse_linear,
    norm_linear,
    norm_log,
    norm_power_margin,
    norm_threshold,
    sum_phases,
)


class TestNormLinear:
    """Тесты для norm_linear."""

    def test_basic(self):
        assert norm_linear(5, 0, 10) == 0.5
        assert norm_linear(0, 0, 10) == 0.0
        assert norm_linear(10, 0, 10) == 1.0

    def test_out_of_bounds_with_cap(self):
        assert norm_linear(-5, 0, 10) == 0.0
        assert norm_linear(15, 0, 10) == 1.0

    def test_out_of_bounds_without_cap(self):
        # Note: norm_linear returns max(0.0, result) even when cap=False
        assert norm_linear(-5, 0, 10, cap=False) == 0.0
        assert norm_linear(15, 0, 10, cap=False) == 1.5

    def test_none_value(self):
        assert norm_linear(None, 0, 10) == 0.0

    def test_equal_min_max(self):
        assert norm_linear(5, 10, 10) == 0.0


class TestNormLog:
    """Тесты для norm_log."""

    def test_basic(self):
        assert abs(norm_log(10, 1, 100) - 0.5) < 0.001
        assert norm_log(1, 1, 100) == 0.0
        assert norm_log(100, 1, 100) == 1.0

    def test_none_or_zero(self):
        assert norm_log(None, 1, 100) == 0.0
        assert norm_log(0, 1, 100) == 0.0
        assert norm_log(-5, 1, 100) == 0.0

    def test_min_value_adjustment(self):
        assert norm_log(10, 0, 100) == norm_log(10, 1, 100)

    def test_equal_min_max(self):
        assert norm_log(10, 10, 10) == 0.0


class TestNormCategorical:
    """Тесты для norm_categorical."""

    def test_exact_match(self):
        mapping = {"a": 1.0, "b": 0.5}
        assert norm_categorical("a", mapping) == 1.0
        assert norm_categorical("b", mapping) == 0.5

    def test_case_insensitive(self):
        mapping = {"A": 1.0}
        assert norm_categorical("a", mapping) == 1.0

    def test_partial_match(self):
        mapping = {"gold": 1.0, "silver": 0.5}
        assert norm_categorical("80 plus gold", mapping, substring_match=True) == 1.0
        assert (
            norm_categorical("silver certified", mapping, substring_match=True) == 0.5
        )

    def test_no_match_returns_default(self):
        mapping = {"a": 1.0}
        assert norm_categorical("b", mapping) == 0.0
        assert norm_categorical("b", mapping, default=0.5) == 0.5

    def test_none_value(self):
        mapping = {"a": 1.0}
        assert norm_categorical(None, mapping) == 0.0


class TestNormThreshold:
    """Тесты для norm_threshold."""

    def test_basic(self):
        thresholds = {10: 0.2, 20: 0.5, 30: 1.0}
        assert norm_threshold(5, thresholds) == 0.0
        assert norm_threshold(10, thresholds) == 0.2
        assert norm_threshold(15, thresholds) == 0.2
        assert norm_threshold(20, thresholds) == 0.5
        assert norm_threshold(25, thresholds) == 0.5
        assert norm_threshold(30, thresholds) == 1.0
        assert norm_threshold(40, thresholds) == 1.0

    def test_none_value(self):
        thresholds = {10: 0.5}
        assert norm_threshold(None, thresholds) == 0.0
        assert norm_threshold(None, thresholds, default=0.5) == 0.5

    def test_unsorted_thresholds(self):
        thresholds = {30: 1.0, 10: 0.2, 20: 0.5}
        assert norm_threshold(15, thresholds) == 0.2


class TestNormInverseLinear:
    """Тесты для norm_inverse_linear."""

    def test_basic(self):
        assert norm_inverse_linear(5, 0, 10) == 0.5
        assert norm_inverse_linear(0, 0, 10) == 1.0
        assert norm_inverse_linear(10, 0, 10) == 0.0

    def test_out_of_bounds(self):
        assert norm_inverse_linear(-5, 0, 10) == 1.0
        assert norm_inverse_linear(15, 0, 10) == 0.0


class TestNormPowerMargin:
    """Тесты для norm_power_margin."""

    def test_basic(self):
        assert norm_power_margin(600, 600) == 0.0
        # ratio = 900/600 = 1.5, max_margin = 1.5 -> ratio >= max_margin -> 1.0
        assert norm_power_margin(900, 600) == 1.0
        # ratio = 1500/600 = 2.5 > 1.5 -> 1.0
        assert norm_power_margin(1500, 600) == 1.0
        # Test intermediate values
        assert (
            norm_power_margin(750, 600) == 0.5
        )  # ratio = 1.25, (1.25-1)/(1.5-1) = 0.5

    def test_edge_cases(self):
        assert norm_power_margin(None, 600) == 0.0
        assert norm_power_margin(600, 0) == 0.0
        assert norm_power_margin(0, 600) == 0.0


class TestExtractNumber:
    """Тесты для extract_number."""

    def test_basic(self):
        assert extract_number("100") == 100.0
        assert extract_number("100.5") == 100.5
        # Note: function replaces ',' with '.', so "1,000" -> "1.000" -> 1.0
        assert extract_number("1,000") == 1.0
        assert extract_number("1,000.5") == 1.0  # "1.000.5" -> first match is 1.0
        # For thousands, use space or no separator
        assert extract_number("1000") == 1000.0
        assert extract_number("1000.5") == 1000.5

    def test_with_text(self):
        assert extract_number("100 W") == 100.0
        assert extract_number("TDP: 65") == 65.0

    def test_no_number(self):
        assert extract_number("no numbers") is None
        assert extract_number("") is None
        assert extract_number(None) is None


class TestExtractPcieVersion:
    """Тесты для extract_pcie_version."""

    def test_basic(self):
        assert extract_pcie_version("4.0") == 4.0
        assert extract_pcie_version("PCIe 5.0") == 5.0
        assert extract_pcie_version("Gen 3") == 3.0

    def test_no_version(self):
        assert extract_pcie_version("unknown") is None
        assert extract_pcie_version("") is None


class TestExtractLanSpeed:
    """Тесты для extract_lan_speed."""

    def test_basic(self):
        assert extract_lan_speed("1 Gb") == 1.0
        assert extract_lan_speed("2.5 Gbit") == 2.5
        assert extract_lan_speed("10 Гбит/с") == 10.0

    def test_fallback(self):
        assert extract_lan_speed("100") == 100.0

    def test_none(self):
        assert extract_lan_speed(None) is None


class TestSumPhases:
    """Тесты для sum_phases."""

    def test_basic(self):
        assert sum_phases("12+2") == 14
        assert sum_phases("8+4+2") == 14
        assert sum_phases("16") == 16

    def test_no_numbers(self):
        assert sum_phases("no phases") == 0
        assert sum_phases("") == 0


class TestFindKeyContains:
    """Тесты для find_key_contains."""

    def test_basic(self):
        specs = {"Socket Type": "AM4", "CPU PCIe": "4.0"}
        assert find_key_contains(specs, "Socket") == "Socket Type"
        assert find_key_contains(specs, "PCIe") == "CPU PCIe"

    def test_multiple_substrings(self):
        specs = {"Max Memory Speed": "3200"}
        assert find_key_contains(specs, "Max", "Memory") == "Max Memory Speed"
        assert find_key_contains(specs, "Max", "Speed") == "Max Memory Speed"

    def test_not_found(self):
        specs = {"Socket": "AM4"}
        assert find_key_contains(specs, "PCIe") is None


class TestGetSpecValue:
    """Тесты для get_spec_value."""

    def test_basic(self):
        specs = {"Socket": "AM4", "PCIe": "4.0"}
        assert get_spec_value(specs, "Socket") == "AM4"
        assert get_spec_value(specs, "PCIe") == "4.0"

    def test_not_found(self):
        specs = {"Socket": "AM4"}
        assert get_spec_value(specs, "PCIe") is None


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
