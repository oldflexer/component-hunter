"""
Тесты для dnsight/components/gpu.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.gpu import GPUComponent


class TestGPUComponent:
    """Тесты для класса GPUComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test GPU"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test GPU Product"

    def test_gpu_component_init(self):
        """Инициализация GPUComponent."""
        with patch("dnsight.components.gpu.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.gpu.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = GPUComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор видеокарты."""
        with patch("dnsight.components.gpu.get_last_score", return_value=85.0):
            component = GPUComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 85.0

    def test_get_benefit(self):
        """Возвращает benefit видеокарты."""
        with patch("dnsight.components.gpu.get_last_benefit", return_value=0.75):
            component = GPUComponent(
                self.db, self.model_id, self.name, product=self.mock_product
            )
            benefit = component.get_benefit()
            assert benefit == 0.75

    def test_get_benefit_no_product(self):
        """Возвращает 0.0 если нет продукта."""
        component = GPUComponent(self.db, self.model_id, self.name)
        component._product = None
        benefit = component.get_benefit()
        assert benefit == 0.0

    def test_get_socket(self):
        """Возвращает пустую строку для сокета GPU."""
        component = GPUComponent(self.db, self.model_id, self.name)
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает версию PCIe."""
        component = GPUComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Интерфейс подключения": "PCIe 4.0"},
        )
        pcie = component.get_pcie_version()
        assert pcie == 4.0

    def test_get_pcie_version_empty(self):
        """Возвращает 0.0 если PCIe не указан."""
        component = GPUComponent(
            self.db, self.model_id, self.name, attrs={"Интерфейс подключения": ""}
        )
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_length(self):
        """Возвращает длину видеокарты в мм."""
        component = GPUComponent(
            self.db, self.model_id, self.name, attrs={"Длина видеокарты": "280 мм"}
        )
        length = component.get_length()
        assert length == 280

    def test_get_length_empty(self):
        """Возвращает 0 если длина не указана."""
        component = GPUComponent(
            self.db, self.model_id, self.name, attrs={"Длина видеокарты": ""}
        )
        length = component.get_length()
        assert length == 0

    def test_get_power(self):
        """Возвращает потребляемую мощность в Ваттах."""
        component = GPUComponent(
            self.db, self.model_id, self.name, attrs={"Потребляемая мощность": "300 Вт"}
        )
        power = component.get_power()
        assert power == 300

    def test_get_power_empty(self):
        """Возвращает 0 если мощность не указана."""
        component = GPUComponent(
            self.db, self.model_id, self.name, attrs={"Потребляемая мощность": ""}
        )
        power = component.get_power()
        assert power == 0

    def test_get_tdp(self):
        """Возвращает TDP (равно power)."""
        component = GPUComponent(
            self.db, self.model_id, self.name, attrs={"Потребляемая мощность": "300 Вт"}
        )
        tdp = component.get_tdp()
        assert tdp == 300
