"""
Тесты для dnsight/components/cpu.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.cpu import CPUComponent


class TestCPUComponent:
    """Тесты для класса CPUComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test CPU"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test CPU Product"

    def test_cpu_component_init(self):
        """Инициализация CPUComponent."""
        with patch("dnsight.components.cpu.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.cpu.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = CPUComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор процессора."""
        with patch("dnsight.components.cpu.get_last_score", return_value=90.0):
            component = CPUComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 90.0

    def test_get_benefit(self):
        """Возвращает benefit процессора."""
        with patch("dnsight.components.cpu.get_last_benefit", return_value=0.85):
            component = CPUComponent(
                self.db, self.model_id, self.name, product=self.mock_product
            )
            benefit = component.get_benefit()
            assert benefit == 0.85

    def test_get_benefit_no_product(self):
        """Возвращает 0.0 если нет продукта."""
        component = CPUComponent(self.db, self.model_id, self.name)
        component._product = None
        benefit = component.get_benefit()
        assert benefit == 0.0

    def test_get_socket(self):
        """Возвращает сокет процессора."""
        component = CPUComponent(
            self.db, self.model_id, self.name, attrs={"Сокет": "AM5"}
        )
        socket = component.get_socket()
        assert socket == "AM5"

    def test_get_socket_empty(self):
        """Возвращает пустую строку если сокет не указан."""
        component = CPUComponent(self.db, self.model_id, self.name, attrs={"Сокет": ""})
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает версию PCIe."""
        component = CPUComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Встроенный контроллер PCI Express": "PCIe 4.0"},
        )
        pcie = component.get_pcie_version()
        assert pcie == 4.0

    def test_get_pcie_version_empty(self):
        """Возвращает 0.0 если PCIe не указан."""
        component = CPUComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Встроенный контроллер PCI Express": ""},
        )
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_tdp(self):
        """Возвращает TDP в Ваттах."""
        component = CPUComponent(
            self.db, self.model_id, self.name, attrs={"Тепловыделение (TDP)": "65 Вт"}
        )
        tdp = component.get_tdp()
        assert tdp == 65

    def test_get_tdp_empty(self):
        """Возвращает 0 если TDP не указан."""
        component = CPUComponent(
            self.db, self.model_id, self.name, attrs={"Тепловыделение (TDP)": ""}
        )
        tdp = component.get_tdp()
        assert tdp == 0

    def test_get_memory_type(self):
        """Возвращает тип памяти."""
        component = CPUComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Тип поддерживаемой памяти": "DDR5"},
        )
        mem_type = component.get_memory_type()
        assert mem_type == "DDR5"

    def test_get_memory_type_empty(self):
        """Возвращает пустую строку если тип памяти не указан."""
        component = CPUComponent(
            self.db, self.model_id, self.name, attrs={"Тип поддерживаемой памяти": ""}
        )
        mem_type = component.get_memory_type()
        assert mem_type == ""
