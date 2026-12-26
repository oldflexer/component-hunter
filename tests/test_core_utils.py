"""
Тесты для dnsight/core/utils.py
"""

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.core.utils import USER_AGENTS, random_sleep, random_ua


class TestRandomUa:
    """Тесты для random_ua."""

    def test_returns_user_agent_from_list(self):
        """random_ua возвращает один из USER_AGENTS."""
        ua = random_ua()
        assert ua in USER_AGENTS

    def test_returns_string(self):
        """random_ua возвращает строку."""
        ua = random_ua()
        assert isinstance(ua, str)
        assert len(ua) > 0

    def test_user_agents_not_empty(self):
        """USER_AGENTS не пуст."""
        assert len(USER_AGENTS) > 0


class TestRandomSleep:
    """Тесты для random_sleep."""

    def test_random_sleep_default_range(self):
        """random_sleep с параметрами по умолчанию не вызывает ошибок."""
        # Используем малый диапазон для ускорения теста
        with (
            patch("dnsight.core.utils.time.sleep") as mock_sleep,
            patch("dnsight.core.utils.random.uniform", return_value=0.5),
        ):
            random_sleep()
            mock_sleep.assert_called_once_with(0.5)

    def test_random_sleep_custom_range(self):
        """random_sleep с пользовательским диапазоном."""
        with (
            patch("dnsight.core.utils.time.sleep") as mock_sleep,
            patch("dnsight.core.utils.random.uniform", return_value=1.5),
        ):
            random_sleep(min_sec=1.0, max_sec=3.0)
            mock_sleep.assert_called_once_with(1.5)
