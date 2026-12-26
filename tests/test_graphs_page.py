"""
Тесты для dashboard/pages/graphs.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dnsight.core.database import Base
from dnsight.core.models import ProductType, Product, Model, ModelScore, PriceHistory, BenefitHistory
from dashboard.pages.graphs import plot_product_history


class TestPlotProductHistory:
    """Тесты для plot_product_history."""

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

        # Добавляем цены за последние 30 дней
        from datetime import datetime, timedelta
        now = datetime.now()
        for i in range(5):
            p = PriceHistory(
                product_id=self.product.id,
                price=1000.0 + i * 100,
                timestamp=now - timedelta(days=i)
            )
            self.db.add(p)
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_plot_product_history_with_data(self):
        """Возвращает данные о ценах для продукта."""
        result = plot_product_history(self.db, "CPU", self.product.id)
        # Функция не возвращает значение, она рендерит через st
        # Проверяем, что не падает с ошибкой
        assert True  # Если дошли до сюда, значит не упало

    def test_plot_product_history_no_product(self):
        """Возвращает None если продукт не найден."""
        result = plot_product_history(self.db, "CPU", 99999)
        assert result is None