"""
Tests for dnsight/services/component_service.py
"""

import sys
from pathlib import Path

import pytest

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


class TestComponentService:
    """Tests for ComponentService."""

    def setup_method(self):
        """Create test in-memory DB."""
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
        self.db.add_all([self.pt_cpu, self.pt_gpu, self.pt_mb])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_type_id_found(self):
        result = self.service.get_type_id(ComponentType.CPU)
        assert result == self.pt_cpu.id

    def test_get_type_id_not_found(self):
        result = self.service.get_type_id(ComponentType.STORAGE)
        assert result is None

    def test_get_models_by_type(self):
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.commit()
        result = self.service.get_models_by_type(ComponentType.CPU)
        assert len(result) == 1
        assert result[0].name == "Test CPU"

    def test_get_models_by_type_empty(self):
        result = self.service.get_models_by_type(ComponentType.CPU)
        assert result == []

    def test_get_products_by_type(self):
        model = Model(name="Test Model", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test Product",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.commit()
        result = self.service.get_products_by_type(ComponentType.CPU)
        assert len(result) == 1
        assert result[0].name == "Test Product"

    def test_get_latest_scores_for_models(self):
        m1 = Model(name="M1", type_id=self.pt_cpu.id)
        m2 = Model(name="M2", type_id=self.pt_cpu.id)
        self.db.add_all([m1, m2])
        self.db.flush()
        self.db.add(ModelScore(model_id=m1.id, score=1000.0, source="test"))
        self.db.add(ModelScore(model_id=m1.id, score=2000.0, source="test"))
        self.db.add(ModelScore(model_id=m2.id, score=1500.0, source="test"))
        self.db.commit()
        result = self.service._get_latest_scores_for_models([m1.id, m2.id])
        assert result[m1.id] == 2000.0
        assert result[m2.id] == 1500.0

    def test_get_latest_scores_for_models_empty(self):
        result = self.service._get_latest_scores_for_models([])
        assert result == {}

    def test_get_attributes_for_products(self):
        attr = Attribute(name="Socket", type_id=self.pt_cpu.id)
        self.db.add(attr)
        self.db.flush()
        model = Model(name="Test Model", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test Product",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(
            AttributeValue(product_id=product.id, attribute_id=attr.id, raw_value="AM4")
        )
        self.db.commit()
        result = self.service._get_attributes_for_products([product.id])
        assert product.id in result
        assert result[product.id]["Socket"] == "AM4"

    def test_get_attributes_for_products_empty(self):
        result = self.service._get_attributes_for_products([])
        assert result == {}

    def test_get_models_by_ids(self):
        m1 = Model(name="M1", type_id=self.pt_cpu.id)
        m2 = Model(name="M2", type_id=self.pt_cpu.id)
        self.db.add_all([m1, m2])
        self.db.commit()
        result = self.service._get_models_by_ids([m1.id, m2.id])
        assert len(result) == 2
        assert result[m1.id].name == "M1"
        assert result[m2.id].name == "M2"

    def test_get_models_by_ids_empty(self):
        result = self.service._get_models_by_ids([])
        assert result == {}

    def test_get_cpu_components_with_score(self):
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=5000.0, source="test"))
        self.db.commit()
        result = self.service.get_cpu_components()
        assert len(result) == 1
        assert result[0].name == "Test CPU"
        assert result[0].get_score() == 5000.0

    def test_get_cpu_components_without_score(self):
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.commit()
        result = self.service.get_cpu_components()
        # CPU без скора теперь включается в список (score=None)
        assert len(result) == 1
        assert result[0].name == "Test CPU"
        assert result[0].get_score() is None

    def test_get_gpu_components_with_score(self):
        model = Model(name="Test GPU", type_id=self.pt_gpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=8000.0, source="test"))
        self.db.commit()
        result = self.service.get_gpu_components()
        assert len(result) == 1
        assert result[0].name == "Test GPU"
        assert result[0].get_score() == 8000.0

    def test_get_product_by_id(self):
        model = Model(name="Test Model", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test Product",
            url="https://example.com",
        )
        self.db.add(product)

    def test_get_models_by_type_type_not_found(self):
        """get_models_by_type возвращает [] когда тип не найден."""
        result = self.service.get_models_by_type(ComponentType.STORAGE)
        assert result == []

    def test_get_products_by_type_type_not_found(self):
        """get_products_by_type возвращает [] когда тип не найден."""
        result = self.service.get_products_by_type(ComponentType.STORAGE)
        assert result == []

    def test_get_cpu_components_no_models(self):
        """get_cpu_components возвращает [] когда нет моделей."""
        result = self.service.get_cpu_components()
        assert result == []

    def test_get_gpu_components_no_models(self):
        """get_gpu_components возвращает [] когда нет моделей."""
        result = self.service.get_gpu_components()
        assert result == []

    def test_get_mb_components_no_products(self):
        """get_mb_components возвращает [] когда нет продуктов."""
        result = self.service.get_mb_components()
        assert result == []

    def test_get_case_components_no_products(self):
        """get_case_components возвращает [] когда нет продуктов."""
        result = self.service.get_case_components()
        assert result == []

    def test_get_ram_components_no_models(self):
        """get_ram_components возвращает [] когда нет моделей."""
        result = self.service.get_ram_components()
        assert result == []

    def test_get_psu_components_no_models(self):
        """get_psu_components возвращает [] когда нет моделей."""
        result = self.service.get_psu_components()
        assert result == []

    def test_get_storage_components_no_models(self):
        """get_storage_components возвращает [] когда нет моделей."""
        result = self.service.get_storage_components()
        assert result == []

    def test_get_cooler_components_no_products(self):
        """get_cooler_components возвращает [] когда нет продуктов."""
        result = self.service.get_cooler_components()
        assert result == []

    def test_get_product_by_id_not_found(self):
        result = self.service.get_product_by_id(99999)
        assert result is None

    def test_get_last_price(self):
        model = Model(name="Test Model", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test Product",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=1000.0))
        self.db.commit()
        result = self.service.get_last_price(product.id)
        assert result == 1000.0

    def test_get_product_component_type_id_none(self):
        """get_product_component возвращает None когда type_id None."""
        product = Product(type_id=None, name="Test", url="https://example.com")
        result = self.service.get_product_component(product)
        assert result is None

    def test_get_product_component_type_obj_none(self):
        """get_product_component возвращает None когда тип не найден в БД."""
        product = Product(type_id=99999, name="Test", url="https://example.com")
        result = self.service.get_product_component(product)
        assert result is None

    def test_get_product_component_model_id_none(self):
        """get_product_component возвращает None когда model_id None для CPU."""
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=None,
            name="Test",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.commit()
        result = self.service.get_product_component(product)
        assert result is None

    def test_get_product_component_model_not_found(self):
        """get_product_component возвращает None когда модель не найдена."""
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=99999,
            name="Test",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.commit()
        result = self.service.get_product_component(product)
        assert result is None

    def test_get_product_component_score_none(self):
        """get_product_component возвращает None когда score is None."""
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.commit()
        result = self.service.get_product_component(product)
        assert result is None

    def test_get_product_component_motherboard(self):
        """get_product_component для Motherboard типа."""
        model = Model(name="Test MB", type_id=self.pt_mb.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_mb.id,
            model_id=model.id,
            name="Test MB Product",
            url="https://example.com",
        )
        self.db.add(product)
        self.db.flush()
        attr = Attribute(name="Socket", type_id=self.pt_mb.id)
        self.db.add(attr)
        self.db.flush()
        self.db.add(
            AttributeValue(product_id=product.id, attribute_id=attr.id, raw_value="AM4")
        )
        self.db.commit()
        result = self.service.get_product_component(product)
        assert result is not None
        assert result.name == "Test MB"

    def test_get_all_components_with_products_cpu(self):
        """get_all_components_with_products для CPU типа."""
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=5000.0, source="test"))
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test CPU Product",
            url="https://example.com",
            is_active=True,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=1000.0))
        self.db.commit()
        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert len(result) == 1
        assert result[0][0].name == "Test CPU Product"

    def test_get_all_components_with_products_no_models(self):
        """get_all_components_with_products возвращает [] когда нет моделей."""
        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert result == []
        assert total == 0

    def test_get_all_components_with_products_no_recent_price(self):
        """get_all_components_with_products пропускает продукты без недавней цены."""
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=5000.0, source="test"))
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test CPU Product",
            url="https://example.com",
            is_active=True,
        )
        self.db.add(product)
        self.db.commit()
        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert result == []
        assert total == 0

    def test_get_all_components_with_products_inactive(self):
        """get_all_components_with_products пропускает неактивные продукты."""
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=5000.0, source="test"))
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test CPU Product",
            url="https://example.com",
            is_active=False,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=1000.0))
        self.db.commit()
        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert result == []
        assert total == 0

    def test_get_all_components_with_products_mb(self):
        """get_all_components_with_products для Motherboard типа."""
        model = Model(name="Test MB", type_id=self.pt_mb.id)
        self.db.add(model)
        self.db.flush()
        product = Product(
            type_id=self.pt_mb.id,
            model_id=model.id,
            name="Test MB Product",
            url="https://example.com",
            is_active=True,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=1000.0))
        self.db.commit()
        result, total = self.service.get_all_components_with_products(
            ComponentType.MOTHERBOARD
        )
        assert len(result) == 1
        assert result[0][0].name == "Test MB Product"

    def test_get_all_components_with_products_component_has_product_and_attrs(self):
        """Компонент создаётся с переданным product и attrs (без N+1 запросов)."""
        model = Model(name="Test CPU", type_id=self.pt_cpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=5000.0, source="test"))
        product = Product(
            type_id=self.pt_cpu.id,
            model_id=model.id,
            name="Test CPU Product",
            url="https://example.com",
            is_active=True,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=1000.0))
        attr = Attribute(
            name="Socket", type_id=self.pt_cpu.id
        )
        self.db.add(attr)
        self.db.flush()
        self.db.add(
            AttributeValue(
                product_id=product.id,
                attribute_id=attr.id,
                raw_value="AM4",
            )
        )
        self.db.commit()
        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        assert len(result) == 1
        product_obj, component = result[0]
        # Проверяем, что компонент использует переданный product (не делает запрос к БД)
        assert component._product is product_obj
        # Проверяем, что атрибуты загружены
        assert component._attrs.get("Socket") == "AM4"

    def test_get_all_components_with_products_gpu(self):
        """get_all_components_with_products для GPU типа."""
        model = Model(name="Test GPU", type_id=self.pt_gpu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=8000.0, source="test"))
        product = Product(
            type_id=self.pt_gpu.id,
            model_id=model.id,
            name="Test GPU Product",
            url="https://example.com/gpu",
            is_active=True,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=500.0))
        self.db.commit()
        result, total = self.service.get_all_components_with_products(ComponentType.GPU)
        assert len(result) == 1
        assert result[0][0].name == "Test GPU Product"

    def test_get_all_components_with_products_psu(self):
        """get_all_components_with_products для PSU типа."""
        self.pt_psu = ProductType(name="PSU")
        self.db.add(self.pt_psu)
        self.db.commit()
        model = Model(name="Test PSU", type_id=self.pt_psu.id)
        self.db.add(model)
        self.db.flush()
        self.db.add(ModelScore(model_id=model.id, score=3000.0, source="test"))
        product = Product(
            type_id=self.pt_psu.id,
            model_id=model.id,
            name="Test PSU Product",
            url="https://example.com/psu",
            is_active=True,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(PriceHistory(product_id=product.id, price=200.0))
        self.db.commit()
        result, total = self.service.get_all_components_with_products(ComponentType.PSU)
        assert len(result) == 1
        assert result[0][0].name == "Test PSU Product"

    @pytest.mark.slow
    def test_get_all_components_with_products_performance(self):
        """Производительность get_all_components_with_products на большом объёме данных."""
        import time

        # Создаём 500 моделей CPU с продуктами, скорами и ценами
        for i in range(500):
            model = Model(name=f"Perf CPU {i}", type_id=self.pt_cpu.id)
            self.db.add(model)
            self.db.flush()
            self.db.add(ModelScore(model_id=model.id, score=5000.0, source="test"))
            product = Product(
                type_id=self.pt_cpu.id,
                model_id=model.id,
                name=f"Perf CPU Product {i}",
                url=f"https://example.com/perf-cpu-{i}",
                is_active=True,
            )
            self.db.add(product)
            self.db.flush()
            self.db.add(PriceHistory(product_id=product.id, price=1000.0))
        self.db.commit()

        start = time.perf_counter()
        result, total = self.service.get_all_components_with_products(ComponentType.CPU)
        elapsed = time.perf_counter() - start

        assert len(result) == 500
        assert total == 500
        # На 500 товарах должно выполняться менее 5 секунд
        assert elapsed < 5.0, f"Слишком медленно: {elapsed:.2f}s"
