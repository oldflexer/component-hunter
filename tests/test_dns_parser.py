"""
Тесты для dnsight/parsers/dns.py (части, не требующие браузера).
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.parsers.dns import DNSParser


class TestDnsParserInit:
    """Тесты для инициализации DNSParser."""

    def test_init_default(self):
        """Проверка значений по умолчанию."""
        parser = DNSParser()
        assert parser.base_url == "https://www.dns-shop.ru"
        assert parser.driver is None
        assert parser.headless is False
        assert parser._pages_processed == 0

    def test_init_headless(self):
        """Инициализация с headless=True."""
        parser = DNSParser(headless=True)
        assert parser.headless is True
        assert parser.driver is None

    def test_parse_category_unknown_category(self):
        """Неизвестная категория вызывает ValueError."""
        parser = DNSParser()
        try:
            parser.parse_category("NonExistentCategory")
            assert False, "Ожидалось ValueError"
        except ValueError as e:
            assert "Unknown category" in str(e)

    def test_parse_category_attempt_unknown_category(self):
        """_parse_category_attempt с неизвестной категорией вызывает ValueError."""
        parser = DNSParser()
        try:
            parser._parse_category_attempt("NonExistentCategory")
            assert False, "Ожидалось ValueError"
        except ValueError as e:
            assert "Unknown category" in str(e)

    def test_parse_product_details_driver_none(self):
        """parse_product_details возвращает пустой dict если драйвер None."""
        parser = DNSParser()
        with patch("dnsight.parsers.dns.is_chrome_installed", return_value=False):
            result = parser.parse_product_details("https://www.dns-shop.ru/product/123")
            assert result == {}

    def test_ensure_driver_no_chrome(self):
        """ensure_driver возвращает None если Chrome не установлен."""
        parser = DNSParser()
        with patch("dnsight.parsers.dns.is_chrome_installed", return_value=False):
            result = parser.ensure_driver()
            assert result is None
            assert parser.driver is None

    def test_close_no_driver(self):
        """close не падает если драйвер None."""
        parser = DNSParser()
        parser.driver = None
        parser.close()  # Не должно вызывать исключений
