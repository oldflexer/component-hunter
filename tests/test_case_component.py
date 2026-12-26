"""
Тесты для dnsight/components/case.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.case import CaseComponent


class TestCaseComponent:
    """Тесты для класса CaseComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test Case"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test Case Product"

    def test_case_component_init(self):
        """Инициализация CaseComponent."""
        with patch("dnsight.components.case.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.case.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = CaseComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор корпуса."""
        with patch("dnsight.components.case.get_last_score", return_value=60.0):
            component = CaseComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 60.0

    def test_get_score_no_model_id(self):
        """Возвращает 0.0 если нет model_id."""
        component = CaseComponent(self.db, None, self.name)
        score = component.get_score()
        assert score == 0.0

    def test_get_benefit(self):
        """Возвращает benefit корпуса."""
        with patch("dnsight.components.case.get_last_benefit", return_value=0.55):
            component = CaseComponent(self.db, self.model_id, self.name, product_id=1)
            benefit = component.get_benefit()
            assert benefit == 0.55

    def test_get_socket(self):
        """Возвращает пустую строку для сокета корпуса."""
        component = CaseComponent(self.db, self.model_id, self.name)
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает 0.0 для PCIe версии корпуса."""
        component = CaseComponent(self.db, self.model_id, self.name)
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_form_factor(self):
        """Возвращает форм-фактор корпуса."""
        component = CaseComponent(
            self.db, self.model_id, self.name, attrs={"Форм-фактор": "ATX"}
        )
        ff = component.get_form_factor()
        assert ff == "atx"

    def test_get_form_factor_empty(self):
        """Возвращает пустую строку если форм-фактор не указан."""
        component = CaseComponent(
            self.db, self.model_id, self.name, attrs={"Форм-фактор": ""}
        )
        ff = component.get_form_factor()
        assert ff == ""

    def test_get_gpu_length_max(self):
        """Возвращает максимальную длину видеокарты в мм."""
        component = CaseComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Максимальная длина видеокарты": "350 мм"},
        )
        length = component.get_gpu_length_max()
        assert length == 350

    def test_get_gpu_length_max_empty(self):
        """Возвращает 0 если длина не указана."""
        component = CaseComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Максимальная длина видеокарты": ""},
        )
        length = component.get_gpu_length_max()
        assert length == 0

    def test_get_cooler_height_max(self):
        """Возвращает максимальную высоту кулера CPU в мм."""
        component = CaseComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Максимальная высота кулера CPU": "160 мм"},
        )
        height = component.get_cooler_height_max()
        assert height == 160

    def test_get_cooler_height_max_empty(self):
        """Возвращает 0 если высота не указана."""
        component = CaseComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Максимальная высота кулера CPU": ""},
        )
        height = component.get_cooler_height_max()
        assert height == 0

    def test_get_fans_count(self):
        """Возвращает количество вентиляторов."""
        component = CaseComponent(
            self.db, self.model_id, self.name, attrs={"Количество вентиляторов": "3"}
        )
        fans = component.get_fans_count()
        assert fans == 3

    def test_get_fans_count_empty(self):
        """Возвращает 0 если вентиляторы не указаны."""
        component = CaseComponent(
            self.db, self.model_id, self.name, attrs={"Количество вентиляторов": ""}
        )
        fans = component.get_fans_count()
        assert fans == 0

    def test_get_supported_form_factors(self):
        """Возвращает список поддерживаемых форм-факторов плат."""
        component = CaseComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Форм-фактор совместимых плат": "ATX, mATX, ITX"},
        )
        ff_list = component.get_supported_form_factors()
        assert ff_list == ["atx", "matx", "itx"]

    def test_get_supported_form_factors_empty(self):
        """Возвращает пустой список если форм-факторы не указаны."""
        component = CaseComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Форм-фактор совместимых плат": ""},
        )
        ff_list = component.get_supported_form_factors()
        assert ff_list == []
