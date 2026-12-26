"""
Тесты для dashboard/pages/queries.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dashboard.pages.queries import get_component_data
from dnsight.config.attributes import ATTR_MODEL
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


class TestGetComponentData:
    """Тесты для get_component_data с изолированной in-memory БД."""

    def setup_method(self):
        # Создаём отдельную in-memory БД для каждого теста
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        # Создаём тип продукта
        self.pt = ProductType(name="TestType")
        self.db.add(self.pt)
        self.db.flush()

        # Создаём модель
        self.model = Model(name="TestModel", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        # Создаём скор модели
        self.score = ModelScore(model_id=self.model.id, score=1500.0, source="test")
        self.db.add(self.score)

        # Создаём атрибут модели
        self.attr_model = Attribute(name=ATTR_MODEL, type_id=self.pt.id)
        self.db.add(self.attr_model)
        self.db.flush()

        # Создаём продукты
        for i in range(5):
            p = Product(
                type_id=self.pt.id,
                model_id=self.model.id,
                name=f"Test Product {i}",
                url=f"https://example.com/product-{i}",
            )
            self.db.add(p)
            self.db.flush()

            # Атрибут модели для продукта
            av = AttributeValue(
                product_id=p.id,
                attribute_id=self.attr_model.id,
                raw_value="TestModel",
            )
            self.db.add(av)

            # Цена
            ph = PriceHistory(product_id=p.id, price=1000.0 + i * 100)
            self.db.add(ph)

        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_component_data_returns_data(self):
        """Проверка что get_component_data возвращает данные."""
        data = get_component_data(self.db, "TestType")
        assert len(data) == 5
        for item in data:
            assert "product_name" in item
            assert "model_name" in item
            assert "score" in item
            assert "price" in item
            assert "benefit" in item

    def test_get_component_data_unknown_type(self):
        """Неизвестный тип возвращает пустой список."""
        data = get_component_data(self.db, "NonExistentType")
        assert data == []

    def test_get_component_data_sorted_by_benefit(self):
        """Данные отсортированы по benefit по убыванию."""
        data = get_component_data(self.db, "TestType")
        benefits = [item["benefit"] for item in data]
        assert benefits == sorted(benefits, reverse=True)

    def test_get_component_data_excludes_products_without_price(self):
        """Товары без цены исключаются из результата."""
        # Создаём продукт без цены
        p = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="No Price Product",
            url="https://example.com/noprice",
        )
        self.db.add(p)
        self.db.commit()

        data = get_component_data(self.db, "TestType")
        product_names = [item["product_name"] for item in data]
        assert "No Price Product" not in product_names
