"""
Тесты для модуля расчёта Benefit (dnsight/calculators/benefit.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text

from dnsight.calculators.benefit import calculate_benefit, update_benefit_for_product
from dnsight.core.database import SessionLocal
from dnsight.core.models import (
    BenefitHistory,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


class TestCalculateBenefit:
    """Тесты для calculate_benefit."""

    def test_basic(self):
        assert calculate_benefit(100, 50) == 2.0
        assert calculate_benefit(50, 100) == 0.5
        assert calculate_benefit(1000, 1000) == 1.0

    def test_zero_price(self):
        assert calculate_benefit(100, 0) == 0.0

    def test_negative_price(self):
        assert calculate_benefit(100, -50) == 0.0

    def test_zero_score(self):
        assert calculate_benefit(0, 100) == 0.0

    def test_both_zero(self):
        assert calculate_benefit(0, 0) == 0.0


class TestUpdateBenefitForProduct:
    """Тесты для update_benefit_for_product."""

    def setup_method(self):
        self.db = SessionLocal()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))
        import uuid

        unique_url = f"https://example.com/test-{uuid.uuid4()}"
        # Создаём ProductType и Model вместо жёстко заданных ID
        self.pt = ProductType(name=f"TestType_{uuid.uuid4().hex[:8]}")
        self.db.add(self.pt)
        self.db.flush()
        self.model = Model(name=f"TestModel_{uuid.uuid4().hex[:8]}", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()
        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test Product",
            url=unique_url,
        )
        self.db.add(self.product)
        self.db.commit()

    def teardown_method(self):
        # Удаляем тестовые данные в обратном порядке зависимостей
        if hasattr(self, "product") and self.product.id:
            self.db.execute(
                text("DELETE FROM benefit_history WHERE product_id = :pid"),
                {"pid": self.product.id},
            )
            self.db.execute(
                text("DELETE FROM price_history WHERE product_id = :pid"),
                {"pid": self.product.id},
            )
            self.db.execute(
                text("DELETE FROM products WHERE id = :pid"), {"pid": self.product.id}
            )
        if hasattr(self, "model") and self.model.id:
            self.db.execute(
                text("DELETE FROM model_scores WHERE model_id = :mid"),
                {"mid": self.model.id},
            )
            self.db.execute(
                text("DELETE FROM models WHERE id = :mid"), {"mid": self.model.id}
            )
        if hasattr(self, "pt") and self.pt.id:
            self.db.execute(
                text("DELETE FROM product_types WHERE id = :tid"), {"tid": self.pt.id}
            )
        self.db.commit()
        self.db.rollback()
        self.db.close()

    def test_no_score(self):
        ph = PriceHistory(product_id=self.product.id, price=1000.0)
        self.db.add(ph)
        self.db.commit()
        update_benefit_for_product(self.product, self.db)
        count = (
            self.db.query(BenefitHistory).filter_by(product_id=self.product.id).count()
        )
        assert count == 0

    def test_no_price(self):
        ms = ModelScore(model_id=self.model.id, score=100.0, source="test")
        self.db.add(ms)
        self.db.commit()
        update_benefit_for_product(self.product, self.db)
        count = (
            self.db.query(BenefitHistory).filter_by(product_id=self.product.id).count()
        )
        assert count == 0

    def test_with_score_and_price(self):
        ms = ModelScore(model_id=self.model.id, score=100.0, source="test")
        self.db.add(ms)
        ph = PriceHistory(product_id=self.product.id, price=500.0)
        self.db.add(ph)
        self.db.commit()
        self.product.model_id = self.model.id
        self.db.commit()
        update_benefit_for_product(self.product, self.db)
        count = (
            self.db.query(BenefitHistory).filter_by(product_id=self.product.id).count()
        )
        assert count == 1
        bh = self.db.query(BenefitHistory).filter_by(product_id=self.product.id).first()
        assert bh.benefit == 0.2
