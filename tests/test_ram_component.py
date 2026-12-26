"""
Тесты для dnsight/components/ram.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.ram import RAMComponent


class TestRAMComponent:
    """Тесты для класса RAMComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test RAM"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test RAM Product"

    def test_ram_component_init(self):
        """Инициализация RAMComponent."""
        with patch("dnsight.components.ram.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.ram.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = RAMComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор памяти."""
        with patch("dnsight.components.ram.get_last_score", return_value=75.0):
            component = RAMComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 75.0

    def test_get_benefit(self):
        """Возвращает benefit памяти."""
        with patch("dnsight.components.ram.get_last_benefit", return_value=0.6):
            component = RAMComponent(self.db, self.model_id, self.name)
            benefit = component.get_benefit()
            assert benefit == 0.6

    def test_get_socket(self):
        """Возвращает пустую строку для сокета памяти."""
        component = RAMComponent(self.db, self.model_id, self.name)
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает 0.0 для PCIe версии памяти."""
        component = RAMComponent(self.db, self.model_id, self.name)
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_capacity(self):
        """Возвращает объём памяти в ГБ."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"Суммарный объем памяти всего комплекта": "32 ГБ"}
        capacity = component.get_capacity()
        assert capacity == 32

    def test_get_capacity_empty(self):
        """Возвращает 0 если объём не указан."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"Суммарный объем памяти всего комплекта": ""}
        capacity = component.get_capacity()
        assert capacity == 0

    def test_get_module_capacity(self):
        """Возвращает объём модуля в ГБ."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"Объем одного модуля памяти": "16 ГБ"}
        capacity = component.get_module_capacity()
        assert capacity == 16

    def test_get_freq(self):
        """Возвращает частоту в МГц."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"Тактовая частота": "3200 МГц"}
        freq = component.get_freq()
        assert freq == 3200

    def test_get_cl(self):
        """Возвращает CL."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"CAS Latency (CL)": "CL16"}
        cl = component.get_cl()
        assert cl == 16

    def test_get_ecc(self):
        """Возвращает наличие ECC."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"ECC-память": "есть"}
        ecc = component.get_ecc()
        assert ecc == "есть"

    def test_get_heatsink(self):
        """Возвращает наличие радиатора."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"Наличие радиатора": "есть"}
        heatsink = component.get_heatsink()
        assert heatsink == "есть"

    def test_get_channels(self):
        """Возвращает количество каналов."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._attrs = {"Количество каналов памяти": "2"}
        channels = component.get_channels()
        assert channels == 2

    def test_get_memory_type(self):
        """Возвращает тип памяти."""
        component = RAMComponent(
            self.db, self.model_id, self.name, attrs={"Тип памяти": "DDR4"}
        )
        mem_type = component.get_memory_type()
        assert mem_type == "DDR4"

    def test_get_form_factor_from_attr(self):
        """Возвращает форм-фактор из атрибута."""
        component = RAMComponent(
            self.db, self.model_id, self.name, attrs={"Форм-фактор": "DIMM"}
        )
        ff = component.get_form_factor()
        assert ff == "DIMM"

    def test_get_form_factor_from_product_name(self):
        """Возвращает форм-фактор из имени продукта."""
        self.mock_product.name = "Test RAM DIMM"
        component = RAMComponent(
            self.db, self.model_id, self.name, product=self.mock_product
        )
        ff = component.get_form_factor()
        assert ff == "DIMM"

    def test_get_form_factor_empty(self):
        """Возвращает пустую строку если форм-фактор не указан."""
        component = RAMComponent(self.db, self.model_id, self.name)
        component._product = None
        ff = component.get_form_factor()
        assert ff == ""
