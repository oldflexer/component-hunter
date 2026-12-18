"""
Тесты для dnsight/config/colors.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.config.colors import (
    COLOR_ACCENT_ERROR,
    COLOR_ACCENT_PRIMARY,
    COLOR_ACCENT_PRIMARY_DIM,
    COLOR_ACCENT_SECONDARY,
    COLOR_ACCENT_SUCCESS,
    COLOR_ACCENT_WARNING,
    COLOR_ACTIVE_OVERLAY,
    COLOR_BACKGROUND,
    COLOR_BORDER,
    COLOR_BORDER_FOCUS,
    COLOR_DIVIDER,
    COLOR_HOVER_OVERLAY,
    COLOR_SHADOW,
    COLOR_SHADOW_LIFT,
    COLOR_SURFACE,
    COLOR_SURFACE_ELEVATED,
    COLOR_SURFACE_HOVER,
    COLOR_TEXT_DISABLED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    get_accent_rgba,
    get_color_hex,
)


class TestColorConstants:
    """Тесты для цветовых констант."""

    def test_colors_are_hex_strings(self):
        """Все цветовые константы являются строками в формате hex."""
        colors = [
            COLOR_BACKGROUND,
            COLOR_SURFACE,
            COLOR_SURFACE_ELEVATED,
            COLOR_SURFACE_HOVER,
            COLOR_TEXT_PRIMARY,
            COLOR_TEXT_SECONDARY,
            COLOR_TEXT_DISABLED,
            COLOR_ACCENT_PRIMARY,
            COLOR_ACCENT_PRIMARY_DIM,
            COLOR_ACCENT_SECONDARY,
            COLOR_ACCENT_SUCCESS,
            COLOR_ACCENT_WARNING,
            COLOR_ACCENT_ERROR,
            COLOR_BORDER,
            COLOR_BORDER_FOCUS,
            COLOR_DIVIDER,
        ]
        for color in colors:
            assert isinstance(color, str)
            assert color.startswith("#")
            assert len(color) == 7  # #RRGGBB

    def test_accent_colors_are_distinct(self):
        """Акцентные цвета различаются."""
        assert COLOR_ACCENT_PRIMARY != COLOR_ACCENT_SECONDARY
        assert COLOR_ACCENT_PRIMARY != COLOR_ACCENT_SUCCESS
        assert COLOR_ACCENT_PRIMARY != COLOR_ACCENT_WARNING
        assert COLOR_ACCENT_PRIMARY != COLOR_ACCENT_ERROR

    def test_text_colors_are_distinct(self):
        """Текстовые цвета различаются."""
        assert COLOR_TEXT_PRIMARY != COLOR_TEXT_SECONDARY
        assert COLOR_TEXT_SECONDARY != COLOR_TEXT_DISABLED

    def test_shadow_colors_contain_rgba(self):
        """Цвета теней содержат rgba."""
        assert COLOR_SHADOW.startswith("rgba(")
        assert COLOR_SHADOW_LIFT.startswith("rgba(")

    def test_overlay_colors_contain_rgba(self):
        """Цвета наложений содержат rgba."""
        assert COLOR_HOVER_OVERLAY.startswith("rgba(")
        assert COLOR_ACTIVE_OVERLAY.startswith("rgba(")


class TestGetColorHex:
    """Тесты для get_color_hex."""

    def test_returns_same_color(self):
        """get_color_hex возвращает тот же цвет."""
        assert get_color_hex("#ff0000") == "#ff0000"
        assert get_color_hex("#00d94d") == "#00d94d"
        assert get_color_hex("#0a0a0a") == "#0a0a0a"


class TestGetAccentRgba:
    """Тесты для get_accent_rgba."""

    def test_returns_rgba_string(self):
        """get_accent_rgba возвращает строку в формате rgba."""
        rgba = get_accent_rgba()
        assert isinstance(rgba, str)
        assert rgba.startswith("rgba(")
        assert rgba.endswith(")")

    def test_returns_correct_rgba_for_known_color(self):
        """Проверка корректного преобразования hex в rgba."""
        rgba = get_accent_rgba(COLOR_ACCENT_PRIMARY, alpha=0.5)
        # COLOR_ACCENT_PRIMARY = #00d94d -> rgb(0, 217, 77)
        assert rgba == "rgba(0, 217, 77, 0.5)"

    def test_default_alpha_is_0_1(self):
        """По умолчанию alpha = 0.1."""
        rgba = get_accent_rgba(COLOR_ACCENT_PRIMARY)
        assert "0.1" in rgba

    def test_custom_alpha(self):
        """Пользовательское значение alpha."""
        rgba = get_accent_rgba("#ff0000", alpha=0.8)
        assert rgba == "rgba(255, 0, 0, 0.8)"

    def test_handles_color_without_hash(self):
        """Работает с цветом без #."""
        rgba = get_accent_rgba("00d94d", alpha=0.5)
        assert rgba == "rgba(0, 217, 77, 0.5)"
