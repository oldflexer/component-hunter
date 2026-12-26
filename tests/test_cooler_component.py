"""
Тесты для dnsight/components/cooler.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.cooler import CoolerComponent


class TestCoolerComponent:
    """Тесты для класса CoolerComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test Cooler"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test Cooler Product"

    def test_cooler_component_init(self):
        """Инициализация CoolerComponent."""
        with patch("dnsight.components.cooler.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.cooler.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = CoolerComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор кулера."""
        with patch("dnsight.components.cooler.get_last_score", return_value=65.0):
            component = CoolerComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 65.0

    def test_get_score_no_model_id(self):
        """Возвращает 0.0 если нет model_id."""
        component = CoolerComponent(self.db, None, self.name)
        score = component.get_score()
        assert score == 0.0

    def test_get_benefit(self):
        """Возвращает benefit кулера."""
        with patch("dnsight.components.cooler.get_last_benefit", return_value=0.7):
            component = CoolerComponent(self.db, self.model_id, self.name, product_id=1)
            benefit = component.get_benefit()
            assert benefit == 0.7

    def test_get_socket(self):
        """Возвращает пустую строку для сокета кулера."""
        component = CoolerComponent(self.db, self.model_id, self.name)
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает 0.0 для PCIe версии кулера."""
        component = CoolerComponent(self.db, self.model_id, self.name)
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_tdp(self):
        """Возвращает TDP кулера в Ваттах."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Рассеиваемая мощность": "150 Вт"}
        )
        tdp = component.get_tdp()
        assert tdp == 150

    def test_get_tdp_empty(self):
        """Возвращает 0 если TDP не указан."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Рассеиваемая мощность": ""}
        )
        tdp = component.get_tdp()
        assert tdp == 0

    def test_get_type(self):
        """Возвращает тип охлаждения."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Тип конструкции": "воздушное"}
        )
        cooler_type = component.get_type()
        assert cooler_type == "воздушное"

    def test_get_type_empty(self):
        """Возвращает пустую строку если тип не указан."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Тип конструкции": ""}
        )
        cooler_type = component.get_type()
        assert cooler_type == ""

    def test_get_noise(self):
        """Возвращает уровень шума в дБА."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Уровень шума": "25 дБА"}
        )
        noise = component.get_noise()
        assert noise == 25

    def test_get_noise_empty(self):
        """Возвращает 0 если шум не указан."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Уровень шума": ""}
        )
        noise = component.get_noise()
        assert noise == 0

    def test_get_sockets(self):
        """Возвращает список поддерживаемых сокетов."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Сокет": "AM5, LGA1700, LGA1200"}
        )
        sockets = component.get_sockets()
        assert sockets == ["AM5", "LGA1700", "LGA1200"]

    def test_get_sockets_empty(self):
        """Возвращает пустой список если сокеты не указаны."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Сокет": ""}
        )
        sockets = component.get_sockets()
        assert sockets == []

    def test_get_height(self):
        """Возвращает высоту кулера в мм."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Высота": "155 мм"}
        )
        height = component.get_height()
        assert height == 155

    def test_get_height_empty(self):
        """Возвращает 0 если высота не указана."""
        component = CoolerComponent(
            self.db, self.model_id, self.name, attrs={"Высота": ""}
        )
        height = component.get_height()
        assert height == 0
