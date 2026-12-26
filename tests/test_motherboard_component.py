"""
Тесты для dnsight/components/motherboard.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.motherboard import MotherboardComponent


class TestMotherboardComponent:
    """Тесты для класса MotherboardComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test MB"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test MB Product"

    def test_motherboard_component_init(self):
        """Инициализация MotherboardComponent."""
        with patch("dnsight.components.motherboard.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch(
                "dnsight.components.motherboard.AttributeValue"
            ) as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = MotherboardComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор материнской платы."""
        with patch("dnsight.components.motherboard.get_last_score", return_value=80.0):
            component = MotherboardComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 80.0

    def test_get_score_no_model_id(self):
        """Возвращает 0.0 если нет model_id."""
        component = MotherboardComponent(self.db, None, self.name)
        score = component.get_score()
        assert score == 0.0

    def test_get_benefit(self):
        """Возвращает benefit материнской платы."""
        with patch("dnsight.components.motherboard.get_last_benefit", return_value=0.7):
            component = MotherboardComponent(
                self.db, self.model_id, self.name, product_id=1
            )
            benefit = component.get_benefit()
            assert benefit == 0.7

    def test_get_socket(self):
        """Возвращает сокет материнской платы."""
        component = MotherboardComponent(
            self.db, self.model_id, self.name, attrs={"Сокет": "AM5"}
        )
        socket = component.get_socket()
        assert socket == "AM5"

    def test_get_socket_empty(self):
        """Возвращает пустую строку если сокет не указан."""
        component = MotherboardComponent(
            self.db, self.model_id, self.name, attrs={"Сокет": ""}
        )
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает версию PCIe."""
        component = MotherboardComponent(
            self.db, self.model_id, self.name, attrs={"Версия PCI Express": "PCIe 4.0"}
        )
        pcie = component.get_pcie_version()
        assert pcie == 4.0

    def test_get_pcie_version_empty(self):
        """Возвращает 0.0 если PCIe не указан."""
        component = MotherboardComponent(
            self.db, self.model_id, self.name, attrs={"Версия PCI Express": ""}
        )
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_phase(self):
        """Возвращает количество фаз питания."""
        component = MotherboardComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Количество фаз питания": "12+1+1"},
        )
        phases = component.get_phase()
        assert phases == 14  # 12 + 1 + 1

    def test_get_phase_empty(self):
        """Возвращает 0 если фазы не указаны."""
        component = MotherboardComponent(
            self.db, self.model_id, self.name, attrs={"Количество фаз питания": ""}
        )
        phases = component.get_phase()
        assert phases == 0

    def test_get_memory_type(self):
        """Возвращает тип памяти."""
        component = MotherboardComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Тип поддерживаемой памяти": "DDR5"},
        )
        mem_type = component.get_memory_type()
        assert mem_type == "DDR5"

    def test_get_form_factor(self):
        """Возвращает форм-фактор."""
        component = MotherboardComponent(
            self.db, self.model_id, self.name, attrs={"Форм-фактор": "ATX"}
        )
        ff = component.get_form_factor()
        assert ff == "atx"

    def test_get_supported_ram_form_factors(self):
        """Возвращает список поддерживаемых форм-факторов памяти."""
        component = MotherboardComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Форм-фактор поддерживаемой памяти": "DIMM, SODIMM"},
        )
        ff_list = component.get_supported_ram_form_factors()
        assert ff_list == ["DIMM", "SODIMM"]

    def test_get_supported_ram_form_factors_empty(self):
        """Возвращает пустой список если форм-факторы не указаны."""
        component = MotherboardComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Форм-фактор поддерживаемой памяти": ""},
        )
        ff_list = component.get_supported_ram_form_factors()
        assert ff_list == []
