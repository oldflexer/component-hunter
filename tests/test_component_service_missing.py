"""
Дополнительные тесты для ComponentService (dnsight/services/component_service.py)
Покрывают краевые случаи для всех типов компонентов.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from dnsight.config.settings import ComponentType
from dnsight.core.database import Base
from dnsight.core.models import (
    Attribute,
    AttributeValue,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)
from dnsight.services.component_service import ComponentService


class TestComponentServiceMissing:
    """Дополнительные тесты для ComponentService."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.service = ComponentService(self.db)

        self.pt_cpu = ProductType(name="CPU")
        self.pt_gpu = ProductType(name="GPU")
        self.pt_mb = ProductType(name="Motherboard")
        self.pt_ram = ProductType(name="RAM")
        self.pt_psu = ProductType(name="PSU")
        self.pt_storage = ProductType(name="Storage")
        self.pt_case = ProductType(name="Case")
        self.pt_cooler = ProductType(name="Cooler")
        self.db.add_all([
            self.pt_cpu, self.pt_gpu, self.pt_mb, self.pt_ram,
            self.pt_psu, self.pt_storage, self.pt_case, self.pt_cooler,
        ])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def _make_model(self, name, type_obj):
        model = Model(name=name, type_id=type_obj.id)
        self.db.add(model)
        self.db.flush()
        return model

    def _make_product(self, name, type_obj, model=None, url=None, is_active=True):
        product = Product(
            type_id=type_obj.id,
            model_id=model.id if model else None,
            name=name,
            url=url or f"https://example.com/{name}",
            is_active=is_active,
        )
        self.db.add(product)
        self.db.flush()
        return product

    def _make_score(self, model, score, source="test"):
        ms = ModelScore(model_id=model.id, score=score, source=source)
        self.db.add(ms)
        return ms

    def _make_price(self, product, price):
        ph = PriceHistory(product_id=product.id, price=price)
        self.db.add(ph)
        return ph

    def _make_attr(self, name, type_obj):
        attr = Attribute(name=name, type_id=type_obj.id)
        self.db.add(attr)
        self.db.flush()
        return attr

    def _make_attr_value(self, product, attr, value):
        av = AttributeValue(product_id=product.id, attribute_id=attr.id, raw_value=value)
        self.db.add(av)
        return av

    def test_get_ram_components_with_data(self):
        """get_ram_components возвращает компоненты с данными."""
        model = self._make_model("Test RAM", self.pt_ram)
        self._make_score(model, 5000.0)
        product = self._make_product("Test RAM Product", self.pt_ram, model)
        self._make_price(product, 5000.0)
        self.db.commit()

        result = self.service.get_ram_components()
        assert len(result) == 1
        assert result[0].name == "Test RAM"
        assert result[0].get_score() == 5000.0

    def test_get_psu_components_with_data(self):
        """get_psu_components возвращает компоненты с данными."""
        model = self._make_model("Test PSU", self.pt_psu)
        self._make_score(model, 6000.0)
        product = self._make_product("Test PSU Product", self.pt_psu, model)
        self._make_price(product, 8000.0)
        self.db.commit()

        result = self.service.get_psu_components()
        assert len(result) == 1
        assert result[0].name == "Test PSU"
        assert result[0].get_score() == 6000.0

    def test_get_storage_components_with_data(self):
        """get_storage_components возвращает компоненты с данными."""
        model = self._make_model("Test SSD", self.pt_storage)
        self._make_score(model, 4000.0)
        product = self._make_product("Test SSD Product", self.pt_storage, model)
        self._make_price(product, 6000.0)
        self.db.commit()

        result = self.service.get_storage_components()
        assert len(result) == 1
        assert result[0].name == "Test SSD"
        assert result[0].get_score() == 4000.0

    def test_get_case_components_with_data(self):
        """get_case_components возвращает компоненты с данными."""
        model = self._make_model("Test Case", self.pt_case)
        self._make_score(model, 3000.0)
        product = self._make_product("Test Case Product", self.pt_case, model)
        self._make_price(product, 5000.0)
        self.db.commit()

        result = self.service.get_case_components()
        assert len(result) == 1
        assert result[0].name == "Test Case"
        assert result[0].get_score() == 3000.0

    def test_get_all_components_with_products_ram(self):
        """get_all_components_with_products для RAM типа."""
        model = self._make_model("Test RAM", self.pt_ram)
        self._make_score(model, 5000.0)
        product = self._make_product("Test RAM Product", self.pt_ram, model, is_active=True)
        self._make_price(product, 5000.0)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.RAM)
        assert len(result) == 1
        assert total == 1
        assert result[0][0].name == "Test RAM Product"

    def test_get_all_components_with_products_psu(self):
        """get_all_components_with_products для PSU типа."""
        model = self._make_model("Test PSU", self.pt_psu)
        self._make_score(model, 6000.0)
        product = self._make_product("Test PSU Product", self.pt_psu, model, is_active=True)
        self._make_price(product, 8000.0)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.PSU)
        assert len(result) == 1
        assert total == 1
        assert result[0][0].name == "Test PSU Product"

    def test_get_all_components_with_products_storage(self):
        """get_all_components_with_products для Storage типа."""
        model = self._make_model("Test SSD", self.pt_storage)
        self._make_score(model, 4000.0)
        product = self._make_product("Test SSD Product", self.pt_storage, model, is_active=True)
        self._make_price(product, 6000.0)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.STORAGE)
        assert len(result) == 1
        assert total == 1
        assert result[0][0].name == "Test SSD Product"

    def test_get_all_components_with_products_case(self):
        """get_all_components_with_products для Case типа."""
        model = self._make_model("Test Case", self.pt_case)
        self._make_score(model, 3000.0)
        product = self._make_product("Test Case Product", self.pt_case, model, is_active=True)
        self._make_price(product, 5000.0)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.CASE)
        assert len(result) == 1
        assert total == 1
        assert result[0][0].name == "Test Case Product"

    def test_get_all_components_with_products_inactive(self):
        """get_all_components_with_products пропускает неактивные продукты."""
        model = self._make_model("Test CPU", self.pt_cpu)
        self._make_score(model, 5000.0)
        product = self._make_product("Test CPU Product", self.pt_cpu, model, is_active=False)
        self._make_price(product, 10000.0)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert result == []
        assert total == 0

    def test_get_all_components_with_products_no_recent_price(self):
        """get_all_components_with_products пропускает продукты без недавней цены."""
        from datetime import UTC, datetime, timedelta
        model = self._make_model("Test CPU", self.pt_cpu)
        self._make_score(model, 5000.0)
        product = self._make_product("Test CPU Product", self.pt_cpu, model, is_active=True)
        old_price = PriceHistory(
            product_id=product.id,
            price=10000.0,
            timestamp=datetime.now(UTC) - timedelta(days=60),
        )
        self.db.add(old_price)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert result == []
        assert total == 0

    def test_get_all_components_with_products_recent_price(self):
        """get_all_components_with_products включает продукты с недавней ценой."""
        from datetime import UTC, datetime, timedelta
        model = self._make_model("Test CPU", self.pt_cpu)
        self._make_score(model, 5000.0)
        product = self._make_product("Test CPU Product", self.pt_cpu, model, is_active=True)
        recent_price = PriceHistory(
            product_id=product.id,
            price=10000.0,
            timestamp=datetime.now(UTC) - timedelta(days=5),
        )
        self.db.add(recent_price)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert len(result) == 1
        assert total == 1
        assert result[0][0].name == "Test CPU Product"

    def test_get_product_component_case(self):
        """get_product_component для Case типа."""
        model = self._make_model("Test Case", self.pt_case)
        product = self._make_product("Test Case Product", self.pt_case, model)
        attr = self._make_attr("Форм-фактор", self.pt_case)
        self._make_attr_value(product, attr, "ATX")
        self.db.commit()

        result = self.service.get_product_component(product)
        assert result is not None
        assert result.name == "Test Case"
        assert result.get_form_factor() == "atx"

    def test_get_product_component_cooler(self):
        """get_product_component для Cooler типа."""
        model = self._make_model("Test Cooler", self.pt_cooler)
        product = self._make_product("Test Cooler Product", self.pt_cooler, model)
        attr = self._make_attr("Тип конструкции", self.pt_cooler)
        self._make_attr_value(product, attr, "воздушное")
        self.db.commit()

        result = self.service.get_product_component(product)
        assert result is not None
        assert result.name == "Test Cooler"
        assert result.get_type() == "воздушное"

    def test_get_product_component_storage(self):
        """get_product_component для Storage типа."""
        model = self._make_model("Test SSD", self.pt_storage)
        self._make_score(model, 4000.0)
        product = self._make_product("Test SSD Product", self.pt_storage, model)
        self.db.commit()

        result = self.service.get_product_component(product)
        assert result is not None
        assert result.name == "Test SSD"
        assert result.get_score() == 4000.0

    def test_get_all_components_with_products_multiple(self):
        """get_all_components_with_products возвращает несколько продуктов."""
        for i in range(3):
            model = self._make_model(f"Test CPU {i}", self.pt_cpu)
            self._make_score(model, 5000.0 + i * 1000)
            product = self._make_product(f"Test CPU Product {i}", self.pt_cpu, model, is_active=True)
            self._make_price(product, 10000.0 + i * 1000)
        self.db.commit()

        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert len(result) == 3
        assert total == 3
        names = [r[0].name for r in result]
        assert "Test CPU Product 0" in names
        assert "Test CPU Product 1" in names
        assert "Test CPU Product 2" in names