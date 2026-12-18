"""
Тесты для dnsight/parsers/passmark.py (части, не требующие браузера).
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.parsers.passmark import PassMarkParser


class TestPassMarkParserInit:
    """Тесты для инициализации PassMarkParser."""

    def test_init_default(self):
        """Проверка значений по умолчанию при инициализации."""
        parser = PassMarkParser()
        assert parser.driver is None
        assert parser.headless is False
        assert parser.cpu_base_url == "https://www.cpubenchmark.net"
        assert parser.gpu_base_url == "https://www.videocardbenchmark.net"

    def test_init_headless(self):
        """Проверка инициализации с headless=True."""
        parser = PassMarkParser(headless=True)
        assert parser.headless is True
        assert parser.driver is None


class TestGetScoreRouting:
    """Тесты для маршрутизации get_score."""

    def setup_method(self):
        self.parser = PassMarkParser()

    def test_get_score_cpu_routes_to_search_cpu(self):
        """Маршрутизация CPU вызывает _search_cpu."""
        with patch.object(self.parser, "_search_cpu", return_value=1500.0) as mock_cpu:
            result = self.parser.get_score("Intel Core i5", "CPU")
            mock_cpu.assert_called_once_with("Intel Core i5")
            assert result == 1500.0

    def test_get_score_gpu_routes_to_search_gpu(self):
        """Маршрутизация GPU вызывает _search_gpu."""
        with patch.object(self.parser, "_search_gpu", return_value=8000.0) as mock_gpu:
            result = self.parser.get_score("NVIDIA RTX 3060", "GPU")
            mock_gpu.assert_called_once_with("NVIDIA RTX 3060")
            assert result == 8000.0

    def test_get_score_cpu_case_insensitive(self):
        """Маршрутизация нечувствительна к регистру типа компонента."""
        with patch.object(self.parser, "_search_cpu", return_value=1200.0) as mock_cpu:
            result = self.parser.get_score("Intel Core i5", "cpu")
            mock_cpu.assert_called_once_with("Intel Core i5")
            assert result == 1200.0

    def test_get_score_gpu_case_insensitive(self):
        """Маршрутизация GPU нечувствительна к регистру."""
        with patch.object(self.parser, "_search_gpu", return_value=9000.0) as mock_gpu:
            result = self.parser.get_score("NVIDIA RTX 3060", "gpu")
            mock_gpu.assert_called_once_with("NVIDIA RTX 3060")
            assert result == 9000.0

    def test_get_score_unsupported_type(self):
        """Неподдерживаемый тип компонента возвращает None."""
        result = self.parser.get_score("Intel Core i5", "RAM")
        assert result is None

    def test_get_score_unsupported_type_lower(self):
        """Неподдерживаемый тип в нижнем регистре возвращает None."""
        result = self.parser.get_score("Intel Core i5", "ram")
        assert result is None

    def test_get_score_unsupported_type_empty(self):
        """Пустой тип компонента возвращает None."""
        result = self.parser.get_score("Intel Core i5", "")
        assert result is None


class TestScoreParsing:
    """Тесты для парсинга скоров из текста."""

    def test_parse_score_from_text(self):
        """Извлечение числа из текста с символами валюты."""
        import re

        score_text = re.sub(r"[^\d.]", "", "2,543 pts")
        assert float(score_text) == 2543.0

    def test_parse_score_from_text_with_decimal(self):
        """Извлечение числа с десятичной точкой."""
        import re

        score_text = re.sub(r"[^\d.]", "", "1,234.56 pts")
        assert float(score_text) == 1234.56

    def test_parse_score_from_text_no_digits(self):
        """Извлечение из текста без цифр."""
        import re

        score_text = re.sub(r"[^\d.]", "", "N/A")
        assert score_text == ""
        try:
            float(score_text)
            assert False, "Должно быть ValueError"
        except ValueError:
            pass


class TestEnsureDriverNoChrome:
    """Тесты для ensure_driver когда Chrome не установлен."""

    def test_ensure_driver_returns_none_when_no_chrome(self):
        """ensure_driver возвращает None если Chrome не установлен."""
        with patch("dnsight.parsers.passmark.is_chrome_installed", return_value=False):
            parser = PassMarkParser()
            result = parser.ensure_driver()
            assert result is None
            assert parser.driver is None


class TestGetDriverErrorHandling:
    """Тесты для обработки ошибок в _get_driver."""

    def test_get_driver_chrome_not_installed_logs_error(self):
        """_get_driver логирует ошибку если Chrome не установлен."""
        parser = PassMarkParser()
        with (
            patch("dnsight.parsers.passmark.is_chrome_installed", return_value=False),
            patch("dnsight.parsers.passmark.logger") as mock_logger,
        ):
            result = parser._get_driver()
            assert result is None
            mock_logger.error.assert_called()

    def test_get_driver_init_exception(self):
        """_get_driver возвращает None при исключении инициализации."""
        parser = PassMarkParser()
        with (
            patch("dnsight.parsers.passmark.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.passmark.uc") as mock_uc,
            patch("dnsight.parsers.passmark.detect_chrome_version", return_value=120),
        ):
            mock_uc.Chrome.side_effect = Exception("Driver init failed")
            with patch("dnsight.parsers.passmark.logger") as mock_logger:
                result = parser._get_driver()
                assert result is None
                assert parser.driver is None
                mock_logger.error.assert_called()

    def test_search_cpu_driver_none(self):
        """_search_cpu возвращает None если драйвер не инициализирован."""
        parser = PassMarkParser()
        with (
            patch.object(parser, "_get_driver", return_value=None),
            patch("dnsight.parsers.passmark.logger") as mock_logger,
        ):
            result = parser._search_cpu("Intel Core i5")
            assert result is None
            mock_logger.error.assert_called_with(
                "Не удалось инициализировать драйвер. Поиск CPU прерван."
            )

    def test_search_gpu_driver_none(self):
        """_search_gpu возвращает None если драйвер не инициализирован."""
        parser = PassMarkParser()
        with (
            patch.object(parser, "_get_driver", return_value=None),
            patch("dnsight.parsers.passmark.logger") as mock_logger,
        ):
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result is None
            mock_logger.error.assert_called_with(
                "Не удалось инициализировать драйвер. Поиск GPU прерван."
            )

    def test_close_driver(self):
        """close закрывает драйвер."""
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        with patch("dnsight.parsers.passmark.logger") as mock_logger:
            parser.close()
            mock_driver.quit.assert_called_once()
            mock_logger.info.assert_called_with("Драйвер PassMark закрыт")

    def test_close_no_driver(self):
        """close не падает если драйвер None."""
        parser = PassMarkParser()
        parser.driver = None
        parser.close()  # Should not raise

    def test_get_score_unsupported_type_logs_error(self):
        """get_score логирует ошибку для неподдерживаемого типа."""
        parser = PassMarkParser()
        with patch("dnsight.parsers.passmark.logger") as mock_logger:
            result = parser.get_score("Intel Core i5", "RAM")
            assert result is None
            mock_logger.error.assert_called_with("Неподдерживаемый тип компонента: RAM")
