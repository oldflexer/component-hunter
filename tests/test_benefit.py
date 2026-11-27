"""
Тесты для модуля расчёта Benefit (dnsight/calculators/benefit.py)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.calculators.benefit import calculate_benefit, update_benefit_for_product
from dnsight.core.models import Product, PriceHistory, ModelScore, BenefitHistory
from dnsight.core.database import SessionLocal


class TestCalculateBenefit:
    """Тесты для calculate_benefit."""

    def test_basic(self):
        assert calculate_benefit(100, 50) == 2.0
        assert calculate_benefit(50, 100) == 0.5
        assert calculate_benefit(1000, 1000) == 1.0

    def test_zero_price(self):
        assert calculate_benefit(100, 0) == 0.0

    def test_zero_score(self):
        assert calculate_benefit(0, 100) == 0.0

    def test_both_zero(self):
        assert calculate_benefit(0, 0) == 0.0


class TestUpdateBenefitForProduct:
    """Тесты для update_benefit_for_product."""

    def setup_method(self):
        self.db = SessionLocal()
        # Используем уникальный URL для каждого теста
        import uuid
        unique_url = f"https://example.com/test-{uuid.uuid4()}"
        self.product = Product(
            type_id=1,
            name="Test Product",
            url=unique_url
        )
        self.db.add(self.product)
        self.db.commit()

    def teardown_method(self):
        self.db.rollback()
        self.db.close()

    def test_no_score(self):
        ph = PriceHistory(product_id=self.product.id, price=1000.0)
        self.db.add(ph)
        self.db.commit()
        update_benefit_for_product(self.product, self.db)
        count = self.db.query(BenefitHistory).filter_by(product_id=self.product.id).count()
        assert count == 0

    def test_no_price(self):
        ms = ModelScore(model_id=1, score=100.0, source="test")
        self.db.add(ms)
        self.db.commit()
        update_benefit_for_product(self.product, self.db)
        count = self.db.query(BenefitHistory).filter_by(product_id=self.product.id).count()
        assert count == 0

    def test_with_score_and_price(self):
        ms = ModelScore(model_id=1, score=100.0, source="test")
        self.db.add(ms)
        ph = PriceHistory(product_id=self.product.id, price=500.0)
        self.db.add(ph)
        self.db.commit()
        self.product.model_id = 1
        self.db.commit()
        update_benefit_for_product(self.product, self.db)
        count = self.db.query(BenefitHistory).filter_by(product_id=self.product.id).count()
        assert count == 1
        bh = self.db.query(BenefitHistory).filter_by(product_id=self.product.id).first()
        assert bh.benefit == 0.2
