"""
Тесты для dashboard/pages/analytics.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dnsight.core.database import Base
from dnsight.core.models import ProductType, Product, Model, ModelScore, PriceHistory, BenefitHistory
from dashboard.pages.analytics import get_type_id, get_daily_averages


class TestGetTypeId:
    """Тесты для get_type_id."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        # Создаём типы продуктов
        self.pt_cpu = ProductType(name="CPU")
        self.pt_gpu = ProductType(name="GPU")
        self.db.add_all([self.pt_cpu, self.pt_gpu])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_type_id_returns_id(self):
        """Возвращает ID типа продукта."""
        type_id = get_type_id(self.db, "CPU")
        assert type_id == self.pt_cpu.id

    def test_get_type_id_returns_none(self):
        """Возвращает None если тип не найден."""
        type_id = get_type_id(self.db, "NonExistent")
        assert type_id is None


class TestGetDailyAverages:
    """Тесты для get_daily_averages."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        # Создаём тип продукта CPU
        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        # Создаём модель и продукт
        self.model = Model(name="Test CPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test CPU",
            url="https://example.com/cpu"
        )
        self.db.add(self.product)
        self.db.flush()

        # Добавляем цены
        from datetime import datetime, timedelta
        now = datetime.now()
        for i in range(5):
            p = PriceHistory(
                product_id=self.product.id,
                price=1000.0 + i * 100,
                timestamp=now - timedelta(days=i)
            )
            self.db.add(p)

        # Добавляем скоры
        self.score = ModelScore(model_id=self.model.id, score=5000.0, source="test")
        self.db.add(self.score)

        # Добавляем benefit
        self.benefit = BenefitHistory(product_id=self.product.id, benefit=0.5)
        self.db.add(self.benefit)
        self.db.commit()

    def test_get_daily_averages_with_data(self):
        """Возвращает средние цены, скоры и benefit."""
        avg_price, avg_score, avg_benefit = get_daily_averages(self.db, "CPU")
        assert not avg_price.empty
        assert not avg_score.empty
        assert not avg_benefit.empty
        assert "date" in avg_price.columns
        assert "avg_price" in avg_price.columns
        assert "date" in avg_score.columns
        assert "avg_score" in avg_score.columns
        assert "date" in avg_benefit.columns
        assert "avg_benefit" in avg_benefit.columns

    def test_get_daily_averages_no_type(self):
        """Возвращает пустые DataFrame если тип не найден."""
        avg_price, avg_score, avg_benefit = get_daily_averages(self.db, "NonExistent")
        assert avg_price.empty
        assert avg_score.empty
        assert avg_benefit.empty

    def test_get_daily_averages_no_products(self):
        """Возвращает пустые DataFrame если нет продуктов."""
        # Создаём тип без продуктов
        pt_empty = ProductType(name="GPU")
        self.db.add(pt_empty)
        self.db.commit()

        avg_price, avg_score, avg_benefit = get_daily_averages(self.db, "GPU")
        assert avg_price.empty
        assert avg_score.empty
        assert avg_benefit.empty

    def test_get_daily_averages_product_without_prices(self):
        """Продукт есть, но нет цен - возвращает пустой DataFrame для цен."""
        # Создаём продукт без цен
        product_no_price = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="No Price CPU",
            url="https://example.com/no-price"
        )
        self.db.add(product_no_price)
        self.db.commit()

        avg_price, avg_score, avg_benefit = get_daily_averages(self.db, "CPU")
        # Цены есть для первого продукта, так что avg_price не пустой
        # Но мы проверяем что функция не падает
        assert isinstance(avg_price, pd.DataFrame)
        assert isinstance(avg_score, pd.DataFrame)
        assert isinstance(avg_benefit, pd.DataFrame)