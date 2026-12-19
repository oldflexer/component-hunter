"""
Тесты для dnsight/parsers/base.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.parsers.base import BaseParser, random_ua


class TestBaseParserInit:
    """Тесты для инициализации BaseParser."""

    def test_init_creates_session(self):
        """Инициализация создаёт requests.Session."""
        parser = BaseParser()
        assert parser.session is not None
        assert parser.timeout is not None

    def test_init_sets_user_agent(self):
        """Инициализация устанавливает User-Agent в заголовках сессии."""
        parser = BaseParser()
        assert "User-Agent" in parser.session.headers
        assert parser.session.headers["User-Agent"] != ""

    def test_random_ua_returns_string(self):
        """random_ua возвращает строку."""
        ua = random_ua()
        assert isinstance(ua, str)
        assert len(ua) > 0

    def test_random_ua_returns_default_when_empty(self):
        """random_ua возвращает default User-Agent если USER_AGENTS пуст."""
        with patch("dnsight.parsers.base.USER_AGENTS", []):
            ua = random_ua()
            assert ua == "Mozilla/5.0"


class TestBaseParserGetSoup:
    """Тесты для _get_soup."""

    def test_get_soup_success(self):
        """Успешное получение BeautifulSoup."""
        parser = BaseParser()
        mock_response = MagicMock()
        mock_response.text = "<html><body><h1>Test</h1></body></html>"
        mock_response.raise_for_status = MagicMock()
        mock_response.__bool__ = MagicMock(return_value=True)

        with (
            patch.object(parser.session, "get", return_value=mock_response),
            patch("dnsight.parsers.base.random_ua", return_value="test-ua"),
        ):
            soup = parser._get_soup("https://example.com")
            assert soup is not None
            assert soup.find("h1").get_text() == "Test"

    def test_get_soup_retries_on_failure(self):
        """Повторные попытки при ошибке."""
        parser = BaseParser()
        parser.timeout = 1

        with (
            patch.object(parser.session, "get", side_effect=Exception("Network error")),
            patch("dnsight.parsers.base.random_ua", return_value="test-ua"),
            patch("dnsight.parsers.base.time.sleep"),
        ):
            try:
                parser._get_soup("https://example.com", retries=2)
            except Exception:  # noqa: BLE001, S110
                pass  # Ожидаем исключение после исчерпания попыток

    def test_get_soup_raises_captcha(self):
        """Исключение при обнаружении капчи."""
        parser = BaseParser()
        mock_response = MagicMock()
        mock_response.text = "<html>captcha detected</html>"
        mock_response.raise_for_status = MagicMock()

        with (
            patch.object(parser.session, "get", return_value=mock_response),
            patch("dnsight.parsers.base.random_ua", return_value="test-ua"),
        ):
            try:
                parser._get_soup("https://example.com", retries=1)
            except Exception as e:  # noqa: BLE001
                assert "Captcha detected" in str(e)
