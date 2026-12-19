"""
Тесты для ComponentService (dnsight/services/component_service.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import uuid

from sqlalchemy import text

from dnsight.config.settings import ComponentType
from dnsight.core.database import SessionLocal, init_db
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
    """Тесты для ComponentService."""

    def setup_method(self):
        self.db = SessionLocal()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))
        init_db()
        self.service = ComponentService(self.db)
        self._setup_test_data()

    def teardown_method(self):
        # Полностью удаляем все тестовые данные, созданные в этом тесте
        test_suffix = getattr(self, "test_suffix", None)
        if test_suffix:
            self.db.execute(
                text(
                    "DELETE FROM price_history WHERE product_id IN (SELECT id FROM products WHERE name LIKE :suffix)"
                ),
                {"suffix": f"TEST_PRODUCT_%_{test_suffix}%"},
            )
            self.db.execute(
                text(
                    "DELETE FROM attribute_values WHERE product_id IN (SELECT id FROM products WHERE name LIKE :suffix)"
                ),
                {"suffix": f"TEST_PRODUCT_%_{test_suffix}%"},
            )
            self.db.execute(
                text(
                    "DELETE FROM benefit_history WHERE product_id IN (SELECT id FROM products WHERE name LIKE :suffix)"
                ),
                {"suffix": f"TEST_PRODUCT_%_{test_suffix}%"},
            )
            self.db.execute(
                text("DELETE FROM products WHERE name LIKE :suffix"),
                {"suffix": f"TEST_PRODUCT_%_{test_suffix}%"},
            )
            self.db.execute(
                text(
                    "DELETE FROM model_scores WHERE model_id IN (SELECT id FROM models WHERE name LIKE :suffix)"
                ),
                {"suffix": f"TEST_%_{test_suffix}"},
            )
            self.db.execute(
                text("DELETE FROM models WHERE name LIKE :suffix"),
                {"suffix": f"TEST_%_{test_suffix}"},
            )
            self.db.execute(
                text(
                    "DELETE FROM attributes WHERE type_id IN (SELECT id FROM product_types WHERE name LIKE :suffix)"
                ),
                {"suffix": f"TEST_%_{test_suffix}"},
            )
            self.db.execute(
                text("DELETE FROM product_types WHERE name LIKE :suffix"),
                {"suffix": f"TEST_%_{test_suffix}"},
            )
            self.db.commit()
        self.db.rollback()
        self.db.close()
        # Dispose engine to release all SQLite connections
        try:
            self.db.get_bind().dispose()
        except Exception:  # noqa: BLE001, S110
            pass

    def _get_or_create_type(self, name):
        pt = self.db.query(ProductType).filter_by(name=name).first()
        if not pt:
            pt = ProductType(name=name)
            self.db.add(pt)
            self.db.flush()
        return pt

    def _setup_test_data(self):
        cpu_type = self._get_or_create_type("CPU")
        gpu_type = self._get_or_create_type("GPU")
        mb_type = self._get_or_create_type("Motherboard")

        self.test_suffix = str(uuid.uuid4())
        self.cpu_model = Model(name=f"TEST_CPU_{self.test_suffix}", type_id=cpu_type.id)
        self.gpu_model = Model(name=f"TEST_GPU_{self.test_suffix}", type_id=gpu_type.id)
        self.mb_model = Model(name=f"TEST_MB_{self.test_suffix}", type_id=mb_type.id)
        self.db.add_all([self.cpu_model, self.gpu_model, self.mb_model])
        self.db.commit()

        self.cpu_product = Product(
            type_id=cpu_type.id,
            model_id=self.cpu_model.id,
            name=f"TEST_PRODUCT_CPU_{self.test_suffix}",
            url=f"https://example.com/cpu-{uuid.uuid4()}",
        )
        self.gpu_product = Product(
            type_id=gpu_type.id,
            model_id=self.gpu_model.id,
            name=f"TEST_PRODUCT_GPU_{self.test_suffix}",
            url=f"https://example.com/gpu-{uuid.uuid4()}",
        )
        self.mb_product = Product(
            type_id=mb_type.id,
            model_id=self.mb_model.id,
            name=f"TEST_PRODUCT_MB_{self.test_suffix}",
            url=f"https://example.com/mb-{uuid.uuid4()}",
        )
        self.db.add_all([self.cpu_product, self.gpu_product, self.mb_product])
        self.db.commit()

        socket_attr = Attribute(name="Сокет", type_id=cpu_type.id)
        self.db.add(socket_attr)
        self.db.commit()

        av1 = AttributeValue(
            product_id=self.cpu_product.id, attribute_id=socket_attr.id, raw_value="AM4"
        )
        self.db.add(av1)
        self.db.commit()

        cpu_score = ModelScore(
            model_id=self.cpu_model.id, score=15000.0, source="passmark"
        )
        gpu_score = ModelScore(
            model_id=self.gpu_model.id, score=12000.0, source="passmark"
        )
        mb_score = ModelScore(
            model_id=self.mb_model.id, score=75.0, source="dns_mb_formula"
        )
        self.db.add_all([cpu_score, gpu_score, mb_score])
        self.db.commit()

        cpu_price = PriceHistory(product_id=self.cpu_product.id, price=15000.0)
        gpu_price = PriceHistory(product_id=self.gpu_product.id, price=30000.0)
        mb_price = PriceHistory(product_id=self.mb_product.id, price=10000.0)
        self.db.add_all([cpu_price, gpu_price, mb_price])
        self.db.commit()

    def test_get_type_id(self):
        type_id = self.service.get_type_id(ComponentType.CPU)
        assert type_id is not None

    def test_get_cpu_components(self):
        cpus = self.service.get_cpu_components()
        test_cpu = [c for c in cpus if c.name == f"TEST_CPU_{self.test_suffix}"]
        assert len(test_cpu) == 1
        assert test_cpu[0].get_score() == 15000.0

    def test_get_gpu_components(self):
        gpus = self.service.get_gpu_components()
        test_gpu = [g for g in gpus if g.name == f"TEST_GPU_{self.test_suffix}"]
        assert len(test_gpu) == 1
        assert test_gpu[0].get_score() == 12000.0

    def test_get_mb_components(self):
        mbs = self.service.get_mb_components()
        test_mb = [m for m in mbs if m.name == f"TEST_MB_{self.test_suffix}"]
        assert len(test_mb) == 1
        assert test_mb[0].get_score() == 75.0

    def test_get_product_component_cpu(self):
        comp = self.service.get_product_component(self.cpu_product)
        assert comp is not None
        assert comp.get_socket() == "AM4"

    def test_get_product_by_id(self):
        product = self.service.get_product_by_id(self.cpu_product.id)
        assert product is not None
        assert product.name == f"TEST_PRODUCT_CPU_{self.test_suffix}"

    def test_get_products_by_type(self):
        products = self.service.get_products_by_type(ComponentType.CPU)
        test_products = [p for p in products if p.id == self.cpu_product.id]
        assert len(test_products) == 1

    def test_get_models_by_type(self):
        models = self.service.get_models_by_type(ComponentType.CPU)
        test_models = [m for m in models if m.name == f"TEST_CPU_{self.test_suffix}"]
        assert len(test_models) == 1
