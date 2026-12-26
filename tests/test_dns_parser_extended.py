"""
Тесты для dnsight/parsers/dns.py (части, требующие моки браузера).
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.parsers.dns import DNSParser


class TestEnsureDriverSuccess:
    def test_ensure_driver_returns_driver_when_chrome_installed(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()

        with (
            patch("dnsight.parsers.dns.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.dns.detect_chrome_version", return_value=120),
            patch("dnsight.parsers.dns.uc") as mock_uc,
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
        ):
            mock_uc.Chrome.return_value = mock_driver
            mock_wait.return_value.until.return_value = MagicMock()

            result = parser.ensure_driver()

            assert result is mock_driver
            assert parser.driver is mock_driver
            mock_uc.Chrome.assert_called_once()
            parser.logger.info.assert_called()

    def test_ensure_driver_returns_cached_driver(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        with patch("dnsight.parsers.dns.is_chrome_installed") as mock_is_chrome:
            result = parser.ensure_driver()

            assert result is mock_driver
            mock_is_chrome.assert_not_called()


class TestGetDriverCached:
    def test_get_driver_returns_existing_driver(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        with patch("dnsight.parsers.dns.is_chrome_installed") as mock_is_chrome:
            result = parser._get_driver()

            assert result is mock_driver
            mock_is_chrome.assert_not_called()

    def test_get_driver_chrome_not_installed_logs_error(self):
        parser = DNSParser()
        parser.logger = MagicMock()

        with patch("dnsight.parsers.dns.is_chrome_installed", return_value=False):
            result = parser._get_driver()



class TestRestartDriver:
    def test_restart_driver_quits_and_recreates(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        parser._pages_processed = 5

        with (
            patch("dnsight.parsers.dns.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.dns.detect_chrome_version", return_value=120),
            patch("dnsight.parsers.dns.uc") as mock_uc,
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
        ):
            new_driver = MagicMock()
            mock_uc.Chrome.return_value = new_driver
            mock_wait.return_value.until.return_value = MagicMock()

            result = parser._restart_driver()

            mock_driver.quit.assert_called_once()
            parser.logger.info.assert_any_call(
                "Драйвер перезапущен для предотвращения утечек памяти"
            )
            assert parser._pages_processed == 0
            assert result is new_driver

    def test_restart_driver_no_driver(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        parser.driver = None

        with patch("dnsight.parsers.dns.is_chrome_installed", return_value=False):
            result = parser._restart_driver()

            assert result is None
            parser.logger.warning.assert_not_called()

    def test_get_driver_init_exception(self):
        parser = DNSParser()
        parser.logger = MagicMock()

        with (
            patch("dnsight.parsers.dns.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.dns.uc") as mock_uc,
            patch("dnsight.parsers.dns.detect_chrome_version", return_value=120),
        ):
            mock_uc.Chrome.side_effect = Exception("Driver init failed")

            result = parser._get_driver()

            assert result is None
            assert parser.driver is None
            parser.logger.error.assert_called()


class TestSafeGet:
    def test_safe_get_success_first_attempt(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        result = parser.safe_get("https://example.com")

        assert result is True
        mock_driver.get.assert_called_once_with("https://example.com")

    def test_safe_get_timeout_then_success(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        from selenium.common.exceptions import TimeoutException

        mock_driver.get.side_effect = [
            TimeoutException("timeout"),
            None,
        ]

        with patch("dnsight.parsers.dns.time.sleep"):
            result = parser.safe_get("https://example.com", max_attempts=3)

            assert result is True
            assert mock_driver.get.call_count == 2
            parser.logger.warning.assert_called()

    def test_safe_get_all_attempts_fail(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        from selenium.common.exceptions import TimeoutException

        mock_driver.get.side_effect = TimeoutException("timeout")

        with patch("dnsight.parsers.dns.time.sleep"):
            result = parser.safe_get("https://example.com", max_attempts=2)

            assert result is False
            assert mock_driver.get.call_count == 2
            parser.logger.error.assert_called()


class TestHandleErrorPage:
    def test_handle_error_page_error_code_found(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        mock_error_elem = MagicMock()
        mock_driver.find_element.return_value = mock_error_elem

        with patch("dnsight.parsers.dns.time.sleep"):
            result = parser._handle_error_page(mock_driver)

            assert result is True
            parser.logger.warning.assert_called_with(
                "Обнаружена страница с ошибкой, применяем cooldown 5 минут..."
            )

    def test_handle_error_page_403_forbidden(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        mock_title_elem = MagicMock()
        mock_title_elem.text = "403 Forbidden"

        mock_driver.find_element.side_effect = [None, mock_title_elem]

        with patch("dnsight.parsers.dns.time.sleep"):
            result = parser._handle_error_page(mock_driver)

            assert result is True
            parser.logger.warning.assert_called_with(
                "Обнаружена ошибка 403 Forbidden, применяем cooldown 5 минут..."
            )

    def test_handle_error_page_no_error(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        from selenium.common.exceptions import NoSuchElementException
        mock_driver.find_element.side_effect = NoSuchElementException("not found")


class TestParseCategoryRetry:
    def test_parse_category_empty_then_success(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        with (
            patch("dnsight.parsers.dns.DNS_CATEGORIES", {"cpu": "https://example.com/cpu"}),
            patch.object(parser, "_get_driver", return_value=mock_driver),
            patch.object(parser, "_parse_category_attempt") as mock_attempt,
            patch("dnsight.parsers.dns.time.sleep"),
        ):
            mock_attempt.side_effect = [
                [],
                [{"name": "Product 1", "url": "https://example.com/p1", "price": 1000}],
            ]

            result = parser.parse_category("cpu")

            assert len(result) == 1
            assert result[0]["name"] == "Product 1"
            assert mock_attempt.call_count == 2

    def test_parse_category_all_attempts_empty(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        with (
            patch("dnsight.parsers.dns.DNS_CATEGORIES", {"cpu": "https://example.com/cpu"}),
            patch.object(parser, "_get_driver", return_value=mock_driver),
            patch.object(parser, "_parse_category_attempt", return_value=[]),
            patch("dnsight.parsers.dns.time.sleep"),
        ):
            result = parser.parse_category("cpu")

            assert result == []
            parser.logger.error.assert_called()


class TestParseProductDetailsWithDriver:
    def test_parse_product_details_characteristics_url_construction(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        from selenium.common.exceptions import NoSuchElementException
        mock_driver.find_element.side_effect = NoSuchElementException("not found")

        with (
            patch.object(parser, "_get_driver", return_value=mock_driver),
            patch.object(parser, "safe_get", return_value=True),
            patch.object(parser, "_handle_error_page", return_value=False),
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
            patch("dnsight.parsers.dns.time.sleep"),
            patch("dnsight.parsers.dns.BeautifulSoup") as mock_bs,
        ):
            mock_wait.return_value.until.return_value = MagicMock()
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = []

            result = parser.parse_product_details("https://www.dns-shop.ru/product/12345")

            assert result == {}
            safe_get_call = parser.safe_get.call_args
            assert "/product/characteristics/12345" in safe_get_call[0][0]


class TestCloseWithDriver:
    def test_close_quits_driver(self):
        parser = DNSParser()
        parser.logger = MagicMock()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        parser.close()

        mock_driver.quit.assert_called_once()
        parser.logger.info.assert_called_with("Драйвер закрыт")