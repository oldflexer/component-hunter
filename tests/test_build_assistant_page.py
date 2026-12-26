"""
Тесты для dashboard/pages/build_assistant.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.build_assistant import format_price, format_tdp


class TestFormatPrice:
    """Тесты для format_price."""

    def test_format_price_none(self):
        """None возвращает тире."""
        assert format_price(None) == "—"

    def test_format_price_zero(self):
        """Ноль возвращает тире."""
        assert format_price(0) == "—"

    def test_format_price_positive(self):
        """Положительная цена форматируется с пробелами."""
        assert format_price(1000) == "1 000 ₽"
        assert format_price(1234567) == "1 234 567 ₽"
        assert format_price(999.4) == "999 ₽"
        assert format_price(999.5) == "1 000 ₽"  # rounding


class TestFormatTdp:
    """Тесты для format_tdp."""

    def test_format_tdp_none(self):
        """None возвращает тире."""
        assert format_tdp(None) == "—"

    def test_format_tdp_zero(self):
        """Ноль возвращает тире."""
        assert format_tdp(0) == "—"

    def test_format_tdp_positive(self):
        """Положительный TDP форматируется с W."""
        assert format_tdp(65) == "65 W"
        assert format_tdp(125) == "125 W"