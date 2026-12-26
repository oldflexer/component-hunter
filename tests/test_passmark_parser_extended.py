"""
Тесты для dnsight/parsers/passmark.py (части, требующие моки браузера).
Покрывают успешную инициализацию драйвера, поиск CPU/GPU, кэширование драйвера.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.parsers.passmark import PassMarkParser


class TestEnsureDriverSuccess:
    """Тесты для ensure_driver при успешной инициализации."""

    def test_ensure_driver_returns_driver_when_chrome_installed(self):
        """ensure_driver возвращает драйвер если Chrome установлен и инициализация успешна."""
        parser = PassMarkParser()
        mock_driver = MagicMock()

        with (
            patch("dnsight.parsers.passmark.is_chrome_installed", return_value=True),
            patch("dnsight.parsers.passmark.detect_chrome_version", return_value=120),
            patch("dnsight.parsers.passmark.uc") as mock_uc,
            patch("dnsight.parsers.passmark.WebDriverWait") as mock_wait,
            patch("dnsight.parsers.passmark.logger") as mock_logger,
        ):
            mock_uc.Chrome.return_value = mock_driver
            mock_wait.return_value.until.return_value = MagicMock()

            result = parser.ensure_driver()

            assert result is mock_driver
            assert parser.driver is mock_driver
            mock_uc.Chrome.assert_called_once()
            mock_logger.info.assert_called_with("Инициализирован ChromeDriver для PassMark")

    def test_ensure_driver_returns_cached_driver(self):
        """ensure_driver возвращает уже созданный драйвер без повторной инициализации."""
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        with patch("dnsight.parsers.passmark.is_chrome_installed") as mock_is_chrome:
            result = parser.ensure_driver()

            assert result is mock_driver
            mock_is_chrome.assert_not_called()


class TestGetDriverCached:
    """Тесты для _get_driver — кэширование драйвера."""

    def test_get_driver_returns_existing_driver(self):
        """_get_driver возвращает существующий драйвер без повторного создания."""
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver

        with patch("dnsight.parsers.passmark.is_chrome_installed") as mock_is_chrome:
            result = parser._get_driver()

            assert result is mock_driver
            mock_is_chrome.assert_not_called()


class TestSearchCpuExactMatch:
    """_search_cpu — точное совпадение."""

    def test_search_cpu_exact_match(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "Intel Core i5-12400"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_score_cell = MagicMock()
        mock_score_cell.get_text.return_value = "15,000 pts"
        mock_table_row.find_all.return_value = [
            MagicMock(), mock_name_cell, MagicMock(), mock_score_cell, MagicMock()
        ]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_cpu("Intel Core i5-12400")
            assert result == 15000.0

    def test_search_cpu_partial_match(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "Intel Core i5-12400F"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_score_cell = MagicMock()
        mock_score_cell.get_text.return_value = "14,500 pts"
        mock_table_row.find_all.return_value = [
            MagicMock(), mock_name_cell, MagicMock(), mock_score_cell, MagicMock()
        ]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_cpu("i5-12400")
            assert result == 14500.0

    def test_search_cpu_no_rows(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = [mock_search_input, Exception("timeout")]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            result = parser._search_cpu("Nonexistent CPU")
            assert result is None
            mock_logger.warning.assert_called()

    def test_search_cpu_no_match(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "AMD Ryzen 5 5600"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_table_row.find_all.return_value = [MagicMock() for _ in range(5)]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_cpu("Intel Core i9")
            assert result is None

    def test_search_cpu_insufficient_columns(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "Intel Core i5-12400"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_table_row.find_all.return_value = [MagicMock(), mock_name_cell]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_cpu("Intel Core i5-12400")
            assert result is None

    def test_search_cpu_score_value_error(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "Intel Core i5-12400"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_score_cell = MagicMock()
        mock_score_cell.get_text.return_value = "N/A"
        mock_table_row.find_all.return_value = [
            MagicMock(), mock_name_cell, MagicMock(), mock_score_cell, MagicMock()
        ]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_cpu("Intel Core i5-12400")
            assert result is None


class TestSearchGpuExactMatch:
    """_search_gpu — точное совпадение."""

    def test_search_gpu_exact_match(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "NVIDIA RTX 3060"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_score_cell = MagicMock()
        mock_score_cell.get_text.return_value = "8,000 pts"
        mock_table_row.find_all.return_value = [MagicMock(), mock_name_cell, mock_score_cell]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result == 8000.0

    def test_search_gpu_partial_match(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "NVIDIA RTX 3060 Ti"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_score_cell = MagicMock()
        mock_score_cell.get_text.return_value = "9,500 pts"
        mock_table_row.find_all.return_value = [MagicMock(), mock_name_cell, mock_score_cell]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_gpu("RTX 3060")
            assert result == 9500.0

    def test_search_gpu_no_rows(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = [mock_search_input, Exception("timeout")]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            result = parser._search_gpu("Nonexistent GPU")
            assert result is None
            mock_logger.warning.assert_called()

    def test_search_gpu_insufficient_columns(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "NVIDIA RTX 3060"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_table_row.find_all.return_value = [MagicMock(), mock_name_cell]
        mock_wait = MagicMock()
        mock_wait.return_value.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result is None


class TestSearchCpuEdgeCases:
    """Граничные случаи для _search_cpu."""

    def test_search_cpu_search_input_not_found(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_wait = MagicMock()
        mock_wait.until.side_effect = Exception("search input not found")
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            result = parser._search_cpu("Intel Core i5")
            assert result is None
            mock_logger.warning.assert_called()

    def test_search_cpu_no_rows_in_table(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = [mock_search_input, MagicMock()]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs, \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = []
            result = parser._search_cpu("Intel Core i5")
            assert result is None
            mock_logger.debug.assert_called()




class TestSearchGpuEdgeCases:
    """Граничные случаи для _search_gpu."""

    def test_search_gpu_search_input_not_found(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_wait = MagicMock()
        mock_wait.until.side_effect = Exception("search input not found")
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result is None
            mock_logger.warning.assert_called()

    def test_search_gpu_no_rows_in_table(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = [mock_search_input, MagicMock()]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs, \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = []
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result is None
            mock_logger.debug.assert_called()

    def test_search_gpu_no_matching_row(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "AMD Radeon RX 6600"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_table_row.find_all.return_value = [MagicMock() for _ in range(3)]
        mock_wait = MagicMock()
        mock_wait.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs, \
             patch("dnsight.parsers.passmark.logger") as mock_logger:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result is None
            mock_logger.debug.assert_called()

    def test_search_gpu_score_value_error(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        mock_driver.get = MagicMock()
        mock_driver.page_source = "<html></html>"
        mock_search_input = MagicMock()
        mock_table_row = MagicMock()
        mock_name_cell = MagicMock()
        mock_name_cell.get_text.return_value = "NVIDIA RTX 3060"
        mock_table_row.select_one.return_value = mock_name_cell
        mock_score_cell = MagicMock()
        mock_score_cell.get_text.return_value = "N/A"
        mock_table_row.find_all.return_value = [MagicMock(), mock_name_cell, mock_score_cell]
        mock_wait = MagicMock()
        mock_wait.until.side_effect = [mock_search_input, mock_table_row]
        with patch("dnsight.parsers.passmark.WebDriverWait", return_value=mock_wait), \
             patch("dnsight.parsers.passmark.time.sleep"), \
             patch("dnsight.parsers.passmark.BeautifulSoup") as mock_bs:
            mock_soup = MagicMock()
            mock_bs.return_value = mock_soup
            mock_soup.select.return_value = [mock_table_row]
            result = parser._search_gpu("NVIDIA RTX 3060")
            assert result is None
class TestGetScoreIntegration:
    """Интеграционные тесты для get_score с моком драйвера."""

    def test_get_score_cpu_success(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        with patch.object(parser, "_search_cpu", return_value=15000.0) as mock_cpu:
            result = parser.get_score("Intel Core i5-12400", "CPU")
            mock_cpu.assert_called_once_with("Intel Core i5-12400")
            assert result == 15000.0

    def test_get_score_gpu_success(self):
        parser = PassMarkParser()
        mock_driver = MagicMock()
        parser.driver = mock_driver
        with patch.object(parser, "_search_gpu", return_value=8000.0) as mock_gpu:
            result = parser.get_score("NVIDIA RTX 3060", "GPU")
            mock_gpu.assert_called_once_with("NVIDIA RTX 3060")
            assert result == 8000.0