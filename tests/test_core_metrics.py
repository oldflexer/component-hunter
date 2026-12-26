"""Тесты для dnsight.core.metrics."""

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from dnsight.core.database import Base
from dnsight.core.metrics import (
    get_delta_ratio,
    get_last_benefit,
    get_last_price,
    get_last_score,
)
from dnsight.core.models import (
    BenefitHistory,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


class TestGetLastPrice:
    """Тесты для get_last_price."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.model = Model(name="Test CPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test CPU",
            url="https://example.com/cpu",
        )
        self.db.add(self.product)
        self.db.flush()

        p1 = PriceHistory(product_id=self.product.id, price=1000.0)
        p2 = PriceHistory(product_id=self.product.id, price=2000.0)
        p1.timestamp = datetime.now() - timedelta(hours=2)
        p2.timestamp = datetime.now() - timedelta(hours=1)
        self.db.add_all([p1, p2])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_price_returns_latest(self):
        """Возвращает последнюю цену (по timestamp, а не по порядку вставки)."""
        price = get_last_price(self.db, self.product.id)
        assert price == 2000.0

    def test_get_last_price_no_price(self):
        """Возвращает None если нет цены."""
        price = get_last_price(self.db, 99999)
        assert price is None


class TestGetLastScore:
    """Тесты для get_last_score."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.model = Model(name="Test CPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        s1 = ModelScore(model_id=self.model.id, score=5000.0, source="test")
        s2 = ModelScore(model_id=self.model.id, score=6000.0, source="test")
        s1.updated_at = datetime.now() - timedelta(hours=2)
        s2.updated_at = datetime.now() - timedelta(hours=1)
        self.db.add_all([s1, s2])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_score_returns_score(self):
        """Возвращает последний скор модели."""
        score = get_last_score(self.db, self.model.id)
        assert score == 6000.0

    def test_get_last_score_no_score(self):
        """Возвращает None если нет скора."""
        score = get_last_score(self.db, 99999)
        assert score is None


class TestGetLastBenefit:
    """Тесты для get_last_benefit."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=None,
            name="Test Product",
            url="https://example.com/product",
        )
        self.db.add(self.product)
        self.db.flush()

        b1 = BenefitHistory(product_id=self.product.id, benefit=0.5)
        b2 = BenefitHistory(product_id=self.product.id, benefit=0.8)
        b1.timestamp = datetime.now() - timedelta(hours=2)
        b2.timestamp = datetime.now() - timedelta(hours=1)
        self.db.add_all([b1, b2])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_benefit_returns_benefit(self):
        """Возвращает benefit продукта."""
        benefit = get_last_benefit(self.db, self.product.id)
        assert benefit == 0.8

    def test_get_last_benefit_no_benefit(self):
        """Возвращает None если нет benefit."""
        benefit = get_last_benefit(self.db, 99999)
        assert benefit is None


class TestGetDeltaRatio:
    """Тесты для get_delta_ratio."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=None,
            name="Test Product",
            url="https://example.com/product",
        )
        self.db.add(self.product)
        self.db.flush()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_delta_ratio_no_benefit(self):
        """Возвращает 1.0 если нет benefit."""
        ratio = get_delta_ratio(self.db, self.product.id)
        assert ratio == 1.0

    def test_get_delta_ratio_with_benefit(self):
        """Возвращает соотношение benefit."""
        bh1 = BenefitHistory(product_id=self.product.id, benefit=100.0)
        bh2 = BenefitHistory(product_id=self.product.id, benefit=50.0)
        bh1.timestamp = datetime.now() - timedelta(days=1)
        bh2.timestamp = datetime.now() - timedelta(days=10)
        self.db.add_all([bh1, bh2])
        self.db.commit()

        ratio = get_delta_ratio(self.db, self.product.id)
        assert ratio == 2.0  # 100 / 50 = 2
