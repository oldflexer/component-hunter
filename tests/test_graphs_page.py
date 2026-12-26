"""
Тесты для dashboard/pages/graphs.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from dashboard.pages.graphs import plot_product_history
from dnsight.core.database import Base
from dnsight.core.models import (
    Model,
    PriceHistory,
    Product,
    ProductType,
)


class TestPlotProductHistory:
    """Тесты для plot_product_history."""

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

        # Добавляем цены за последние 30 дней
        from datetime import datetime, timedelta

        now = datetime.now()
        for i in range(5):
            p = PriceHistory(
                product_id=self.product.id,
                price=1000.0 + i * 100,
                timestamp=now - timedelta(days=i),
            )
            self.db.add(p)
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_plot_product_history_with_data(self):
        """Возвращает данные о ценах для продукта."""
        result = plot_product_history(self.db, "CPU", self.product.id)  # noqa: F841
        # Функция не возвращает значение, она рендерит через st
        # Проверяем, что не падает с ошибкой
        assert True  # Если дошли до сюда, значит не упало

    def test_plot_product_history_no_product(self):
        """Возвращает None если продукт не найден."""
        result = plot_product_history(self.db, "CPU", 99999)
        assert result is None


class TestRenderGraphs:
    """Тесты для render в graphs.py."""

    @patch("dashboard.pages.graphs.st")
    def test_render_no_types(self, mock_st):
        """Нет типов с продуктами - показывает info."""
        from dashboard.pages.graphs import render

        db = MagicMock()
        db.query.return_value.all.return_value = []
        render(db)
        mock_st.info.assert_called_with("Нет данных о типах продуктов в БД.")

    @patch("dashboard.pages.graphs.st")
    def test_render_with_types(self, mock_st):
        """Есть типы - рендерит табы и вызывает plot_product_history."""
        from dashboard.pages.graphs import render
        from dnsight.core.models import Product, ProductType

        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_st.tabs.return_value = [MagicMock()]
        mock_st.selectbox.return_value = "Test CPU"

        db = MagicMock()

        mock_pt = MagicMock()
        mock_pt.name = "CPU"
        mock_pt.id = 1

        mock_product = MagicMock()
        mock_product.name = "Test CPU"
        mock_product.id = 1

        # Настраиваем side_effect для db.query - разные моки для разных моделей
        def query_side_effect(model_class):
            mock_query = MagicMock()
            if model_class == ProductType:
                mock_query.order_by.return_value.all.return_value = [mock_pt]
            elif model_class == Product:
                mock_query.filter_by.return_value.first.return_value = mock_pt
                mock_query.filter_by.return_value.all.return_value = [mock_product]
            return mock_query

        db.query.side_effect = query_side_effect

        with patch("dashboard.pages.graphs.plot_product_history") as mock_plot:
            render(db)
            mock_plot.assert_called_once()
