"""
Тесты для dashboard/pages/tables.py
"""
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from dnsight.core.database import Base
from dnsight.core.models import ProductType, Product
from dashboard.pages.tables import get_table_data, get_table_count, parse_id_input


class TestParseIdInput:
    """Тесты для parse_id_input."""

    def test_single_ids(self):
        assert parse_id_input("1,3,5") == [1, 3, 5]

    def test_range(self):
        assert parse_id_input("1-5") == [1, 2, 3, 4, 5]

    def test_mixed(self):
        assert parse_id_input("1,3-5,7") == [1, 3, 4, 5, 7]

    def test_spaces_and_duplicates(self):
        assert parse_id_input(" 1 , 3 - 5 , 3 ") == [1, 3, 4, 5]

    def test_invalid_input(self):
        assert parse_id_input("abc") == []
        assert parse_id_input("") == []


class TestGetTableData:
    """Тесты для get_table_data с изолированной in-memory БД."""

    def setup_method(self):
        # Создаём отдельную in-memory БД для каждого теста
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        # Создаём тестовый тип продукта и продукты
        self.pt = ProductType(name="TestType")
        self.db.add(self.pt)
        self.db.flush()
        for i in range(15):
            p = Product(
                type_id=self.pt.id,
                name=f"Product {i}",
                url=f"https://example.com/product-{i}",
            )
            self.db.add(p)
        self.db.commit()

        # Подменяем SessionLocal в модуле tables на нашу тестовую сессию
        self._session_patch = patch("dashboard.pages.tables.SessionLocal", return_value=self.db)
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    def test_get_table_data_all(self):
        """Получение всех записей без лимита."""
        data = get_table_data("products")
        test_products = [p for p in data if p["name"].startswith("Product ")]
        assert len(test_products) == 15

    def test_get_table_data_with_limit(self):
        """Получение ограниченного количества записей."""
        data = get_table_data("products", limit=5)
        assert len(data) == 5

    def test_get_table_data_with_offset(self):
        """Получение записей со смещением."""
        first_page = get_table_data("products", limit=5, offset=0)
        second_page = get_table_data("products", limit=5, offset=5)
        assert len(first_page) == 5
        assert len(second_page) == 5
        assert first_page[0]["id"] != second_page[0]["id"]

    def test_get_table_data_limit_and_offset(self):
        """Комбинация limit и offset."""
        data = get_table_data("products", limit=3, offset=10)
        assert len(data) == 3
        assert data[0]["name"] == "Product 10"

    def test_get_table_data_unknown_table(self):
        """Неизвестная таблица возвращает пустой список."""
        data = get_table_data("nonexistent_table")
        assert data == []

    def test_get_table_count(self):
        """Подсчёт общего количества записей."""
        count = get_table_count("products")
        assert count == 15


class TestRenderTableWithDataEditor:
    """Тесты для render_table_with_data_editor."""

    def test_render_table_with_data_editor_signature(self):
        """Проверка сигнатуры функции."""
        from dashboard.pages.tables import render_table_with_data_editor
        import inspect
        sig = inspect.signature(render_table_with_data_editor)
        params = list(sig.parameters.keys())
        assert "db" in params
        assert "table_name" in params
        assert "id_column" in params
        assert "display_columns" in params