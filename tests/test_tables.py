"""
Тесты для dashboard/pages/tables.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dashboard.pages.tables import get_table_count, get_table_data, parse_id_input
from dnsight.core.database import Base
from dnsight.core.models import Product, ProductType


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
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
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
        self._session_patch = patch(
            "dashboard.pages.tables.SessionLocal", return_value=self.db
        )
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

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="TestType")
        self.db.add(self.pt)
        self.db.flush()
        for i in range(3):
            p = Product(
                type_id=self.pt.id,
                name=f"Product {i}",
                url=f"https://example.com/product-{i}",
            )
            self.db.add(p)
        self.db.commit()

        self._session_patch = patch(
            "dashboard.pages.tables.SessionLocal", return_value=self.db
        )
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    @patch("dashboard.pages.tables.st")
    def test_render_table_empty(self, mock_st):
        """Таблица без данных показывает info."""
        mock_st.session_state = {}
        mock_st.button.return_value = False
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.data_editor.return_value = MagicMock()

        from dashboard.pages.tables import render_table_with_data_editor

        render_table_with_data_editor(
            self.db, "nonexistent_table", "id", ["id", "name"]
        )
        mock_st.info.assert_called()

    @patch("dashboard.pages.tables.st")
    def test_render_table_with_data(self, mock_st):
        """Таблица с данными отображает data_editor."""
        mock_st.session_state = {}
        mock_st.button.return_value = False
        mock_st.columns.side_effect = lambda n: [
            MagicMock() for _ in range(n if isinstance(n, int) else len(n))
        ]
        mock_st.data_editor.return_value = MagicMock()

        from dashboard.pages.tables import render_table_with_data_editor

        render_table_with_data_editor(
            self.db, "product_types", "id", ["id", "name", "description"]
        )
        mock_st.data_editor.assert_called()
        mock_st.dataframe.assert_not_called()

    @patch("dashboard.pages.tables.st")
    def test_render_table_delete_selected(self, mock_st):
        """Таблица с данными отображает data_editor без удаления."""
        mock_st.session_state = {}
        mock_st.button.return_value = False
        mock_st.columns.side_effect = lambda n: [
            MagicMock() for _ in range(n if isinstance(n, int) else len(n))
        ]
        mock_st.data_editor.return_value = MagicMock()

        from dashboard.pages.tables import render_table_with_data_editor

        render_table_with_data_editor(
            self.db, "product_types", "id", ["id", "name", "description"]
        )
        mock_st.data_editor.assert_called()


class TestRender:
    """Тесты для render."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="TestType")
        self.db.add(self.pt)
        self.db.commit()

        self._session_patch = patch(
            "dashboard.pages.tables.SessionLocal", return_value=self.db
        )
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    @patch("dashboard.pages.tables.st")
    def test_render(self, mock_st):
        """Render отображает радиокнопки и загружает активную таблицу."""
        mock_st.session_state = MagicMock()
        mock_st.session_state.__contains__ = lambda self, key: False
        mock_st.session_state.__getitem__ = lambda self, key: 0
        mock_st.session_state.__setitem__ = lambda self, key, val: None
        mock_st.radio.return_value = 0
        mock_st.rerun.return_value = None

        with patch(
            "dashboard.pages.tables.render_table_with_data_editor"
        ) as mock_render_editor:  # noqa: F841
            from dashboard.pages.tables import render

            render(self.db)
            mock_st.markdown.assert_called()
            mock_st.radio.assert_called()

    @patch("dashboard.pages.tables.st")
    def test_render_different_table(self, mock_st):
        """Render переключает таблицы при выборе другой радиокнопки."""
        mock_st.session_state = MagicMock()
        mock_st.session_state.__contains__ = lambda self, key: True
        mock_st.session_state.__getitem__ = lambda self, key: 1
        mock_st.session_state.__setitem__ = lambda self, key, val: None
        mock_st.radio.return_value = 1
        mock_st.rerun.return_value = None

        with patch(
            "dashboard.pages.tables.render_table_with_data_editor"
        ) as mock_render_editor:
            from dashboard.pages.tables import render

            render(self.db)
            mock_st.markdown.assert_called()
            mock_st.radio.assert_called()
            mock_render_editor.assert_called()


class TestRenderTablePagination:
    """Тесты для пагинации в render_table_with_data_editor."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="TestType")
        self.db.add(self.pt)
        self.db.commit()

        self._session_patch = patch(
            "dashboard.pages.tables.SessionLocal", return_value=self.db
        )
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    @patch("dashboard.pages.tables.st")
    def test_page_adjustment_when_out_of_bounds(self, mock_st):
        """Страница корректируется если она вышла за границы."""
        mock_st.session_state = {"page_products": 5, "page_size_products": 25}
        mock_st.button.return_value = False
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_st.data_editor.return_value = MagicMock()
        mock_st.data_editor.return_value.__getitem__ = lambda self, key: [False]
        mock_st.data_editor.return_value.loc = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__ = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__.return_value.tolist = list

        with (
            patch("dashboard.pages.tables.get_table_count", return_value=10),
            patch("dashboard.pages.tables.get_table_data", return_value=[]),
        ):
            from dashboard.pages.tables import render_table_with_data_editor

            render_table_with_data_editor(self.db, "products", "id", ["id", "name"])
            # Страница должна быть скорректирована до последней (1)
            assert mock_st.session_state["page_products"] == 1


class TestRenderTableDeleteById:
    """Тесты для удаления по ID в render_table_with_data_editor."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="TestType")
        self.db.add(self.pt)
        self.db.commit()

        self._session_patch = patch(
            "dashboard.pages.tables.SessionLocal", return_value=self.db
        )
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    @patch("dashboard.pages.tables.st")
    def test_delete_by_id_invalid_input(self, mock_st):
        """Удаление по ID с некорректным вводом не падает."""
        mock_st.session_state = {}
        mock_st.button.return_value = False
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_st.data_editor.return_value = MagicMock()
        mock_st.data_editor.return_value.__getitem__ = lambda self, key: [False]
        mock_st.data_editor.return_value.loc = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__ = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__.return_value.tolist = list
        mock_st.text_input.return_value = "abc"

        with (
            patch("dashboard.pages.tables.get_table_count", return_value=0),
            patch("dashboard.pages.tables.get_table_data", return_value=[]),
        ):
            from dashboard.pages.tables import render_table_with_data_editor

            render_table_with_data_editor(self.db, "products", "id", ["id", "name"])
