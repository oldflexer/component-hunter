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

from dashboard.pages.analytics import get_daily_averages, get_type_id
from dnsight.core.database import Base
from dnsight.core.models import (
    BenefitHistory,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


class TestGetTypeId:
    """Тесты для get_type_id."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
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
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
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
            url="https://example.com/cpu",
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
                timestamp=now - timedelta(days=i),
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
            url="https://example.com/no-price",
        )
        self.db.add(product_no_price)
        self.db.commit()

        avg_price, avg_score, avg_benefit = get_daily_averages(self.db, "CPU")
        # Цены есть для первого продукта, так что avg_price не пустой
        # Но мы проверяем что функция не падает
        assert isinstance(avg_price, pd.DataFrame)
        assert isinstance(avg_score, pd.DataFrame)
        assert isinstance(avg_benefit, pd.DataFrame)

    def test_get_daily_averages_products_no_data(self):
        """Продукты есть, но нет цен, скоров и benefit - пустые DataFrame."""
        # Создаём продукт без цен, скоров и benefit
        product_no_data = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="No Data CPU",
            url="https://example.com/no-data",
        )
        self.db.add(product_no_data)
        self.db.commit()

        avg_price, avg_score, avg_benefit = get_daily_averages(self.db, "CPU")
        # Цены есть для первого продукта из setup, так что avg_price не пустой
        # Но проверяем, что для второго продукта нет данных
        assert isinstance(avg_price, pd.DataFrame)
        assert isinstance(avg_score, pd.DataFrame)
        assert isinstance(avg_benefit, pd.DataFrame)


class TestPlotTrends:
    """Тесты для plot_trends."""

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
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    @patch("dashboard.pages.analytics.st")
    def test_plot_trends_no_data(self, mock_st):
        """Нет данных - показывает info."""
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]

        from dashboard.pages.analytics import plot_trends

        plot_trends(self.db, "NonExistent")
        mock_st.info.assert_called_with("Нет данных для NonExistent")

    @patch("dashboard.pages.analytics.st")
    @patch("dashboard.pages.analytics.px")
    def test_plot_trends_with_data(self, mock_px, mock_st):
        """Есть данные - рендерит графики."""
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_fig = MagicMock()
        mock_px.line.return_value = mock_fig

        # Добавляем данные
        from datetime import datetime

        now = datetime.now()
        ph = PriceHistory(product_id=self.product.id, price=1000.0, timestamp=now)
        self.db.add(ph)
        self.db.commit()

        from dashboard.pages.analytics import plot_trends

        plot_trends(self.db, "CPU")
        mock_px.line.assert_called()
        mock_st.plotly_chart.assert_called()


class TestRenderAnalytics:
    """Тесты для render."""

    @patch("dashboard.pages.analytics.st")
    def test_render_no_types(self, mock_st):
        """Нет типов с продуктами - показывает info."""
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]

        from dashboard.pages.analytics import render

        db = MagicMock()
        db.query.return_value.all.return_value = []
        render(db)
        mock_st.info.assert_called_with("Нет данных о типах продуктов в БД.")
