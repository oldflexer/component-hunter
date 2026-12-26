"""
Тесты для dnsight/components/storage.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.storage import StorageComponent


class TestStorageComponent:
    """Тесты для класса StorageComponent."""

    def setup_method(self):
        """Создаёт моки для тестов."""
        self.db = MagicMock()
        self.model_id = 1
        self.name = "Test SSD"

        # Мок продукта
        self.mock_product = MagicMock()
        self.mock_product.id = 1
        self.mock_product.name = "Test SSD Product"

        # Мок атрибутов
        self.mock_attrs = {
            "Ёмкость": "1000 ГБ",
            "Интерфейс": "NVMe",
            "Скорость чтения": "3500 МБ/с",
            "Скорость записи": "3000 МБ/с",
            "TBW": "600 ТБ",
            "DWPD": "1.5",
            "Гарантия": "5 лет",
        }

    def test_storage_component_init(self):
        """Инициализация StorageComponent."""
        with patch("dnsight.components.storage.Product") as mock_product_class:
            mock_product_class.query.filter_by.return_value.first.return_value = (
                self.mock_product
            )
            with patch("dnsight.components.storage.AttributeValue") as mock_attr_value:
                mock_attr_value.query.filter_by.return_value.all.return_value = []
                component = StorageComponent(self.db, self.model_id, self.name)
                assert component.model_id == self.model_id
                assert component.name == self.name

    def test_get_score(self):
        """Возвращает скор накопителя."""
        with patch("dnsight.components.storage.get_last_score", return_value=85.0):
            component = StorageComponent(self.db, self.model_id, self.name)
            score = component.get_score()
            assert score == 85.0

    def test_get_benefit(self):
        """Возвращает benefit накопителя."""
        with patch("dnsight.components.storage.get_last_benefit", return_value=0.8):
            component = StorageComponent(self.db, self.model_id, self.name)
            benefit = component.get_benefit()
            assert benefit == 0.8

    def test_get_socket(self):
        """Возвращает пустую строку для сокета накопителя."""
        component = StorageComponent(self.db, self.model_id, self.name)
        socket = component.get_socket()
        assert socket == ""

    def test_get_pcie_version(self):
        """Возвращает 0.0 для PCIe версии накопителя."""
        component = StorageComponent(self.db, self.model_id, self.name)
        pcie = component.get_pcie_version()
        assert pcie == 0.0

    def test_get_capacity_with_tb(self):
        """Возвращает ёмкость в ГБ для ТБ."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Объем накопителя": "2 TB"}
        capacity = component.get_capacity()
        assert capacity == 2000  # 2 * 1000 = 2000 ГБ

    def test_get_capacity_with_gb(self):
        """Возвращает ёмкость в ГБ для ГБ."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Объем накопителя": "500 ГБ"}
        capacity = component.get_capacity()
        assert capacity == 500

    def test_get_capacity_empty(self):
        """Возвращает 0 если ёмкость не указана."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Объем накопителя": ""}
        capacity = component.get_capacity()
        assert capacity == 0

    def test_get_capacity_no_match(self):
        """get_capacity возвращает 0 если нет совпадения regex."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Ёмкость": "invalid"}
        capacity = component.get_capacity()
        assert capacity == 0

    def test_get_interface(self):
        """Возвращает интерфейс накопителя."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Интерфейс": "NVMe"}
        interface = component.get_interface()
        assert interface == "NVMe"

    def test_get_interface_empty(self):
        """Возвращает пустую строку если интерфейс не указан."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Интерфейс": ""}
        interface = component.get_interface()
        assert interface == ""

    def test_get_read_speed(self):
        """Возвращает скорость чтения в МБ/с."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {
            "Максимальная скорость последовательного чтения": "3500 МБ/с"
        }
        speed = component.get_read_speed()
        assert speed == 3500

    def test_get_read_speed_empty(self):
        """get_read_speed возвращает 0 если raw пустой."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальная скорость последовательного чтения": ""}
        speed = component.get_read_speed()
        assert speed == 0

    def test_get_read_speed_no_match(self):
        """get_read_speed возвращает 0 если нет совпадения regex."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальная скорость последовательного чтения": "invalid"}
        speed = component.get_read_speed()
        assert speed == 0

    def test_get_read_speed_gb_unit(self):
        """get_read_speed конвертирует ГБ в МБ."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальная скорость последовательного чтения": "2 ГБ/с"}
        speed = component.get_read_speed()
        assert speed == 2000  # 2 * 1000

    def test_get_write_speed(self):
        """Возвращает скорость записи в МБ/с."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {
            "Максимальная скорость последовательной записи": "3000 МБ/с"
        }
        speed = component.get_write_speed()
        assert speed == 3000

    def test_get_write_speed_empty(self):
        """get_write_speed возвращает 0 если raw пустой."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальная скорость последовательной записи": ""}
        speed = component.get_write_speed()
        assert speed == 0

    def test_get_write_speed_no_match(self):
        """get_write_speed возвращает 0 если нет совпадения regex."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальная скорость последовательной записи": "invalid"}
        speed = component.get_write_speed()
        assert speed == 0

    def test_get_write_speed_gb_unit(self):
        """get_write_speed конвертирует ГБ в МБ."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальная скорость последовательной записи": "3 ГБ/с"}
        speed = component.get_write_speed()
        assert speed == 3000  # 3 * 1000

    def test_get_tbw(self):
        """Возвращает ресурс записи в ТБ."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальный ресурс записи (TBW)": "600 ТБ"}
        tbw = component.get_tbw()
        assert tbw == 600

    def test_get_tbw_empty(self):
        """get_tbw возвращает 0 если raw пустой."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальный ресурс записи (TBW)": ""}
        tbw = component.get_tbw()
        assert tbw == 0

    def test_get_tbw_no_match(self):
        """get_tbw возвращает 0 если нет совпадения regex."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальный ресурс записи (TBW)": "invalid"}
        tbw = component.get_tbw()
        assert tbw == 0

    def test_get_tbw_pb_unit(self):
        """get_tbw конвертирует PB в ТБ."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"Максимальный ресурс записи (TBW)": "2 PB"}
        tbw = component.get_tbw()
        assert tbw == 2000  # 2 * 1000

    def test_get_dwpd(self):
        """Возвращает DWPD."""
        component = StorageComponent(
            self.db, self.model_id, self.name, attrs={"DWPD": "1.5"}
        )
        dwpd = component.get_dwpd()
        assert dwpd == 1.5

    def test_get_dwpd_empty(self):
        """get_dwpd возвращает 0.0 если raw пустой."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._attrs = {"DWPD": ""}
        dwpd = component.get_dwpd()
        assert dwpd == 0.0

    def test_get_warranty(self):
        """Возвращает гарантию."""
        component = StorageComponent(
            self.db, self.model_id, self.name, attrs={"Гарантия": "5 лет"}
        )
        warranty = component.get_warranty()
        assert warranty == "5 лет"

    def test_get_warranty_empty(self):
        """Возвращает пустую строку если гарантия не указана."""
        component = StorageComponent(
            self.db, self.model_id, self.name, attrs={"Гарантия": ""}
        )
        warranty = component.get_warranty()
        assert warranty == ""

    def test_load_attrs_no_product(self):
        """_load_attrs возвращает пустой dict если нет продукта."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._product = None
        attrs = component._load_attrs()
        assert attrs == {}

    def test_load_attrs_skips_none_attribute(self):
        """_load_attrs пропускает атрибуты с None attribute."""
        component = StorageComponent(self.db, self.model_id, self.name)
        component._product = self.mock_product
        mock_av = MagicMock()
        mock_av.attribute = None
        mock_av.raw_value = "test"
        self.db.query.return_value.filter_by.return_value.all.return_value = [mock_av]
        attrs = component._load_attrs()
        assert attrs == {}
