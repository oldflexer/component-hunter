"""Тесты для парсеров: ленивая инициализация ChromeDriver и устойчивость к отсутствию Chrome."""

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dnsight.parsers.dns import DNSParser
from dnsight.parsers.passmark import PassMarkParser


class TestDNSParserDriver:
    """Тесты ленивой инициализации драйвера DNSParser."""

    def test_driver_is_none_before_init(self):
        """До вызова ensure_driver() драйвер не создаётся (ленивая инициализация)."""
        parser = DNSParser()
        assert parser.driver is None

    def test_ensure_driver_returns_none_when_chrome_missing(self):
        """Если Chrome не установлен, ensure_driver() возвращает None, а не падает."""
        parser = DNSParser()
        with patch("dnsight.parsers.dns.is_chrome_installed", return_value=False):
            assert parser.ensure_driver() is None
        assert parser.driver is None

    def test_ensure_driver_creates_driver_when_chrome_available(self):
        """Если Chrome доступен, ensure_driver() создаёт и кэширует драйвер."""
        parser = DNSParser()
        fake_driver = MagicMock()
        with (
            patch("dnsight.parsers.dns.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.dns.detect_chrome_version", return_value=120),
            patch(
                "dnsight.parsers.dns.uc.Chrome", return_value=fake_driver
            ) as mock_chrome,
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
        ):
            mock_wait.return_value.until.return_value = True
            driver = parser.ensure_driver()
            assert driver is fake_driver
            assert parser.driver is fake_driver
            mock_chrome.assert_called_once()
            # Повторный вызов не создаёт новый драйвер
            assert parser.ensure_driver() is fake_driver
            assert mock_chrome.call_count == 1

    def test_ensure_driver_returns_none_on_init_failure(self):
        """Если ChromeDriver не удалось создать, ensure_driver() возвращает None."""
        parser = DNSParser()
        with (
            patch("dnsight.parsers.dns.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.dns.detect_chrome_version", return_value=120),
            patch("dnsight.parsers.dns.uc.Chrome", side_effect=Exception("boom")),
        ):
            assert parser.ensure_driver() is None
        assert parser.driver is None


class TestPassMarkParserDriver:
    """Тесты ленивой инициализации драйвера PassMarkParser."""

    def test_driver_is_none_before_init(self):
        parser = PassMarkParser()
        assert parser.driver is None

    def test_ensure_driver_returns_none_when_chrome_missing(self):
        parser = PassMarkParser()
        with patch("dnsight.parsers.passmark.is_chrome_installed", return_value=False):
            assert parser.ensure_driver() is None
        assert parser.driver is None

    def test_ensure_driver_creates_driver_when_chrome_available(self):
        parser = PassMarkParser()
        fake_driver = MagicMock()
        with (
            patch("dnsight.parsers.passmark.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.passmark.detect_chrome_version", return_value=120),
            patch(
                "dnsight.parsers.passmark.uc.Chrome", return_value=fake_driver
            ) as mock_chrome,
            patch("dnsight.parsers.passmark.WebDriverWait") as mock_wait,
        ):
            mock_wait.return_value.until.return_value = True
            driver = parser.ensure_driver()
            assert driver is fake_driver
            assert parser.driver is fake_driver
            mock_chrome.assert_called_once()
            assert parser.ensure_driver() is fake_driver
            assert mock_chrome.call_count == 1

    def test_ensure_driver_returns_none_on_init_failure(self):
        parser = PassMarkParser()
        with (
            patch("dnsight.parsers.passmark.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.passmark.detect_chrome_version", return_value=120),
            patch("dnsight.parsers.passmark.uc.Chrome", side_effect=Exception("boom")),
        ):
            assert parser.ensure_driver() is None
        assert parser.driver is None


class TestSQLiteBusyTimeout:
    """Тесты настройки busy_timeout для SQLite (защита от 'database is locked')."""

    def test_busy_timeout_pragma_is_set(self):
        from dnsight.core.database import engine

        with engine.connect() as conn:
            result = conn.exec_driver_sql("PRAGMA busy_timeout").scalar()
            assert result == 30000

    def test_foreign_keys_pragma_is_set(self):
        from dnsight.core.database import engine

        with engine.connect() as conn:
            result = conn.exec_driver_sql("PRAGMA foreign_keys").scalar()
            assert result == 1


class TestParseIdInput:
    """Тесты парсера ввода ID на странице «Таблицы»."""

    def test_single_ids(self):
        from dashboard.pages.tables import parse_id_input

        assert parse_id_input("1,3,5") == [1, 3, 5]

    def test_range(self):
        from dashboard.pages.tables import parse_id_input

        assert parse_id_input("1-5") == [1, 2, 3, 4, 5]

    def test_mixed(self):
        from dashboard.pages.tables import parse_id_input

        assert parse_id_input("1,3-5,7") == [1, 3, 4, 5, 7]

    def test_spaces_and_duplicates(self):
        from dashboard.pages.tables import parse_id_input

        assert parse_id_input(" 1 , 3 - 5 , 3 ") == [1, 3, 4, 5]

    def test_invalid_input(self):
        from dashboard.pages.tables import parse_id_input

        assert parse_id_input("abc") == []
        assert parse_id_input("") == []


class TestSafeGet:
    """Тесты safe_get: повторные попытки при таймауте."""

    def test_safe_get_success(self):
        parser = DNSParser()
        parser.driver = MagicMock()
        assert parser.safe_get("http://example.com") is True
        parser.driver.get.assert_called_once_with("http://example.com")

    def test_safe_get_retries_then_fails(self):
        from selenium.common.exceptions import TimeoutException

        parser = DNSParser()
        parser.driver = MagicMock()
        parser.driver.get.side_effect = TimeoutException("timeout")
        with patch("dnsight.parsers.dns.time.sleep"):
            assert parser.safe_get("http://example.com", max_attempts=3) is False
        assert parser.driver.get.call_count == 3

    def test_safe_get_retries_then_succeeds(self):
        from selenium.common.exceptions import TimeoutException

        parser = DNSParser()
        parser.driver = MagicMock()
        parser.driver.get.side_effect = [TimeoutException("t"), None]
        with patch("dnsight.parsers.dns.time.sleep"):
            assert parser.safe_get("http://example.com", max_attempts=3) is True
        assert parser.driver.get.call_count == 2


class TestParseCategory:
    """Тесты parse_category: валидация и парсинг с моками."""

    def test_unknown_category_raises(self):
        import pytest

        parser = DNSParser()
        with pytest.raises(ValueError):
            parser.parse_category("no_such_category")

    def test_returns_empty_when_driver_unavailable(self):
        parser = DNSParser()
        with (
            patch.object(parser, "_get_driver", return_value=None),
            patch("dnsight.parsers.dns.time.sleep"),
        ):
            assert parser.parse_category("cpu") == []

    def test_parses_products_from_page(self):
        parser = DNSParser()
        fake_driver = MagicMock()
        fake_driver.page_source = (
            '<div class="catalog-product">'
            '<a class="catalog-product__name" href="/product/123/">Test CPU 1</a>'
            '<div class="product-buy__price_active">12 345 ₽</div>'
            "</div>"
            '<div class="catalog-product">'
            '<a class="catalog-product__name" href="/product/456/">Test CPU 2</a>'
            '<div class="product-buy__price">67 890 ₽</div>'
            "</div>"
        )
        fake_driver.execute_script.return_value = 1000
        with (
            patch.object(parser, "_get_driver", return_value=fake_driver),
            patch.object(parser, "safe_get", return_value=True),
            patch.object(parser, "_handle_error_page", return_value=False),
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
            patch("dnsight.parsers.dns.time.sleep"),
            patch("dnsight.parsers.dns.random.uniform", return_value=0),
        ):
            mock_wait.return_value.until.return_value = MagicMock()
            products = parser.parse_category("cpu", max_items=10)
        assert len(products) == 2
        assert products[0]["name"] == "Test CPU 1"
        assert products[0]["price"] == 12345.0
        assert products[0]["url"] == "https://www.dns-shop.ru/product/123/"
        assert products[0]["image_url"] is None
        assert products[1]["price"] == 67890.0
        assert products[1]["image_url"] is None


class TestParseProductImage:
    """Тесты извлечения URL изображения из карточки товара."""

    def test_extracts_image_url_from_data_src(self):
        parser = DNSParser()
        fake_driver = MagicMock()
        fake_driver.page_source = (
            '<div class="catalog-product">'
            '<a class="catalog-product__name" href="/product/123/">Test CPU 1</a>'
            '<div class="product-buy__price_active">12 345 ₽</div>'
            '<div class="catalog-product__image">'
            '<a class="catalog-product__image-link" href="/product/123/">'
            '<picture><img data-src="https://c.dns-shop.ru/thumb/st4/fit/200/200/abc123.jpg"></picture>'
            "</a></div>"
            "</div>"
        )
        fake_driver.execute_script.return_value = 1000
        with (
            patch.object(parser, "_get_driver", return_value=fake_driver),
            patch.object(parser, "safe_get", return_value=True),
            patch.object(parser, "_handle_error_page", return_value=False),
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
            patch("dnsight.parsers.dns.time.sleep"),
            patch("dnsight.parsers.dns.random.uniform", return_value=0),
        ):
            mock_wait.return_value.until.return_value = MagicMock()
            products = parser.parse_category("cpu", max_items=10)
        assert len(products) == 1
        assert (
            products[0]["image_url"]
            == "https://c.dns-shop.ru/thumb/st4/fit/200/200/abc123.jpg"
        )

    def test_extracts_image_url_from_src(self):
        parser = DNSParser()
        fake_driver = MagicMock()
        fake_driver.page_source = (
            '<div class="catalog-product">'
            '<a class="catalog-product__name" href="/product/456/">Test CPU 2</a>'
            '<div class="product-buy__price">67 890 ₽</div>'
            '<div class="catalog-product__image">'
            '<a class="catalog-product__image-link" href="/product/456/">'
            '<picture><img src="https://c.dns-shop.ru/thumb/st4/fit/200/200/def456.jpg"></picture>'
            "</a></div>"
            "</div>"
        )
        fake_driver.execute_script.return_value = 1000
        with (
            patch.object(parser, "_get_driver", return_value=fake_driver),
            patch.object(parser, "safe_get", return_value=True),
            patch.object(parser, "_handle_error_page", return_value=False),
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
            patch("dnsight.parsers.dns.time.sleep"),
            patch("dnsight.parsers.dns.random.uniform", return_value=0),
        ):
            mock_wait.return_value.until.return_value = MagicMock()
            products = parser.parse_category("cpu", max_items=10)
        assert len(products) == 1
        assert (
            products[0]["image_url"]
            == "https://c.dns-shop.ru/thumb/st4/fit/200/200/def456.jpg"
        )

    def test_returns_none_when_no_image(self):
        parser = DNSParser()
        fake_driver = MagicMock()
        fake_driver.page_source = (
            '<div class="catalog-product">'
            '<a class="catalog-product__name" href="/product/789/">Test CPU No Image</a>'
            '<div class="product-buy__price_active">5000 ₽</div>'
            "</div>"
        )
        fake_driver.execute_script.return_value = 1000
        with (
            patch.object(parser, "_get_driver", return_value=fake_driver),
            patch.object(parser, "safe_get", return_value=True),
            patch.object(parser, "_handle_error_page", return_value=False),
            patch("dnsight.parsers.dns.WebDriverWait") as mock_wait,
            patch("dnsight.parsers.dns.time.sleep"),
            patch("dnsight.parsers.dns.random.uniform", return_value=0),
        ):
            mock_wait.return_value.until.return_value = MagicMock()
            products = parser.parse_category("cpu", max_items=10)
        assert len(products) == 1
        assert products[0]["image_url"] is None


class TestParseProductDetails:
    """Тесты parse_product_details."""

    def test_returns_empty_when_driver_unavailable(self):
        parser = DNSParser()
        with patch.object(parser, "_get_driver", return_value=None):
            assert (
                parser.parse_product_details("https://www.dns-shop.ru/product/123/")
                == {}
            )


class TestHandleErrorPage:
    """Тесты _handle_error_page: обнаружение страниц ошибок и 403."""

    def test_detects_error_code_div(self):
        """Обнаружение div.error-code на странице ошибки."""
        parser = DNSParser()
        fake_driver = MagicMock()
        fake_driver.find_element.return_value = MagicMock()
        with patch("dnsight.parsers.dns.time.sleep"):
            assert parser._handle_error_page(fake_driver) is True

    def test_detects_403_forbidden(self):
        """Обнаружение 403 Forbidden в заголовке страницы."""
        parser = DNSParser()
        fake_driver = MagicMock()
        error_elem = MagicMock()
        error_elem.text = "403 Forbidden"
        # Первое find_element (div.error-code) выбрасывает исключение
        # Второе find_element (div.title) возвращает элемент с 403
        fake_driver.find_element.side_effect = [
            None,
            error_elem,
        ]
        with patch("dnsight.parsers.dns.time.sleep"):
            assert parser._handle_error_page(fake_driver) is True

    def test_no_error_page(self):
        """Отсутствие страницы ошибки — возвращает False."""
        parser = DNSParser()
        fake_driver = MagicMock()
        fake_driver.find_element.side_effect = Exception("not found")
        assert parser._handle_error_page(fake_driver) is False


class TestNormalizeGpuModel:
    """Тесты normalize_gpu_model из saver.py."""

    def test_normalizes_nvidia_rtx(self):
        from dnsight.workers.saver import normalize_gpu_model

        result = normalize_gpu_model("GeForce RTX 3060 Ti")
        assert result == "GeForce RTX 3060 Ti"

    def test_normalizes_nvidia_gtx(self):
        from dnsight.workers.saver import normalize_gpu_model

        result = normalize_gpu_model("GeForce GTX 1660 SUPER")
        assert result == "GeForce GTX 1660 SUPER"

    def test_normalizes_amd_rx(self):
        from dnsight.workers.saver import normalize_gpu_model

        result = normalize_gpu_model("Radeon RX 6650 GRE")
        assert result == "Radeon RX 6650 GRE"

    def test_normalizes_unknown_returns_cleaned(self):
        from dnsight.workers.saver import normalize_gpu_model

        result = normalize_gpu_model("Some Unknown Card [OC Edition]")
        assert result == "Some Unknown Card"
