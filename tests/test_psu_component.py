"""
Тесты для dnsight/components/psu.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.psu import PSUComponent


class TestPSUComponent:
    """Тесты для класса PSUComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test PSU"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test PSU Product"

    def test_psu_component_init(self):
        """Инициализация PSUComponent."""
        with patch("dnsight.components.psu.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.psu.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = PSUComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор БП."""
        with patch("dnsight.components.psu.get_last_score", return_value=70.0):
            component = PSUComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 70.0

    def test_get_benefit(self):
        """Возвращает benefit БП."""
        with patch("dnsight.components.psu.get_last_benefit", return_value=0.65):
            component = PSUComponent(
                self.db, self.model_id, self.name, product=self.mock_product
            )
            benefit = component.get_benefit()
            assert benefit == 0.65

    def test_get_benefit_no_product(self):
        """Возвращает 0.0 если нет продукта."""
        component = PSUComponent(self.db, self.model_id, self.name)
        component._product = None
        benefit = component.get_benefit()
        assert benefit == 0.0

    def test_get_socket(self):
        """Возвращает пустую строку для сокета БП."""
        component = PSUComponent(self.db, self.model_id, self.name)
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает 0.0 для PCIe версии БП."""
        component = PSUComponent(self.db, self.model_id, self.name)
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_power(self):
        """Возвращает мощность БП в Ваттах."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Мощность (номинал)": "650 Вт"}
        )
        power = component.get_power()
        assert power == 650

    def test_get_power_empty(self):
        """Возвращает 0 если мощность не указана."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Мощность (номинал)": ""}
        )
        power = component.get_power()
        assert power == 0

    def test_get_cert(self):
        """Возвращает сертификат 80 PLUS."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Сертификат 80 PLUS": "Gold"}
        )
        cert = component.get_cert()
        assert cert == "Gold"

    def test_get_cert_empty(self):
        """Возвращает пустую строку если сертификат не указан."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Сертификат 80 PLUS": ""}
        )
        cert = component.get_cert()
        assert cert == ""

    def test_get_cables(self):
        """Возвращает тип кабелей."""
        component = PSUComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Отстегивающиеся кабели": "Full Modular"},
        )
        cables = component.get_cables()
        assert cables == "Full Modular"

    def test_get_cables_empty(self):
        """Возвращает пустую строку если кабели не указаны."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Отстегивающиеся кабели": ""}
        )
        cables = component.get_cables()
        assert cables == ""

    def test_get_sleeving(self):
        """Возвращает тип оплетки проводов."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Оплетка проводов": "есть"}
        )
        sleeving = component.get_sleeving()
        assert sleeving == "есть"

    def test_get_sleeving_empty(self):
        """Возвращает пустую строку если оплетка не указана."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Оплетка проводов": ""}
        )
        sleeving = component.get_sleeving()
        assert sleeving == ""

    def test_get_protections(self):
        """Возвращает технологии защиты."""
        component = PSUComponent(
            self.db,
            self.model_id,
            self.name,
            attrs={"Технологии защиты": "OVP, OCP, OPP"},
        )
        protections = component.get_protections()
        assert protections == "OVP, OCP, OPP"

    def test_get_protections_empty(self):
        """Возвращает пустую строку если защиты не указаны."""
        component = PSUComponent(
            self.db, self.model_id, self.name, attrs={"Технологии защиты": ""}
        )
        protections = component.get_protections()
        assert protections == ""
