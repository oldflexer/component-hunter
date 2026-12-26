"""
Тесты для системы аудит-лога (Эпик 12.4).
Покрывают модель ChangeLog, функцию log_change и страницу дашборда.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dnsight.core.database import Base, log_change
from dnsight.core.models import ChangeLog, Product, ProductType


class TestChangeLogModel:
    """Тесты для модели ChangeLog."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_create_change_log_entry(self):
        """Создание записи в ChangeLog."""
        entry = ChangeLog(
            table_name="products",
            record_id=1,
            action="INSERT",
            old_values=None,
            new_values='{"name": "Test Product", "price": 1000}',
            changed_by=None,
        )
        self.db.add(entry)
        self.db.commit()

        saved = self.db.query(ChangeLog).filter_by(table_name="products").first()
        assert saved is not None
        assert saved.record_id == 1
        assert saved.action == "INSERT"
        assert saved.table_name == "products"

    def test_change_log_query_by_table(self):
        """Запрос записей по имени таблицы."""
        entries = [
            ChangeLog(table_name="products", record_id=1, action="INSERT", new_values='{"a": 1}'),
            ChangeLog(table_name="products", record_id=2, action="UPDATE", old_values='{"a": 1}', new_values='{"a": 2}'),
            ChangeLog(table_name="models", record_id=1, action="INSERT", new_values='{"name": "Model 1"}'),
        ]
        for e in entries:
            self.db.add(e)
        self.db.commit()

        product_logs = self.db.query(ChangeLog).filter_by(table_name="products").all()
        assert len(product_logs) == 2

        model_logs = self.db.query(ChangeLog).filter_by(table_name="models").all()
        assert len(model_logs) == 1

    def test_change_log_query_by_action(self):
        """Запрос записей по типу действия."""
        entries = [
            ChangeLog(table_name="products", record_id=1, action="INSERT", new_values='{"a": 1}'),
            ChangeLog(table_name="products", record_id=2, action="DELETE", old_values='{"a": 1}'),
        ]
        for e in entries:
            self.db.add(e)
        self.db.commit()

        inserts = self.db.query(ChangeLog).filter_by(action="INSERT").all()
        assert len(inserts) == 1

        deletes = self.db.query(ChangeLog).filter_by(action="DELETE").all()
        assert len(deletes) == 1


class TestLogChangeFunction:
    """Тесты для функции log_change."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_log_change_insert(self):
        """log_change создаёт запись для INSERT."""
        log_change(
            self.db,
            table_name="products",
            record_id=42,
            action="INSERT",
            new_values={"name": "Test Product", "price": 10000},
        )
        self.db.commit()

        logs = self.db.query(ChangeLog).filter_by(
            table_name="products", action="INSERT"
        ).all()
        assert len(logs) == 1
        assert logs[0].record_id == 42
        assert "Test Product" in logs[0].new_values

    def test_log_change_update(self):
        """log_change создаёт запись для UPDATE."""
        log_change(
            self.db,
            table_name="products",
            record_id=42,
            action="UPDATE",
            old_values={"price": 20000},
            new_values={"price": 25000},
        )
        self.db.commit()

        logs = self.db.query(ChangeLog).filter_by(
            table_name="products", action="UPDATE"
        ).all()
        assert len(logs) == 1
        assert logs[0].record_id == 42

    def test_log_change_delete(self):
        """log_change создаёт запись для DELETE."""
        log_change(
            self.db,
            table_name="products",
            record_id=42,
            action="DELETE",
            old_values={"name": "Deleted Product"},
        )
        self.db.commit()

        logs = self.db.query(ChangeLog).filter_by(
            table_name="products", action="DELETE"
        ).all()
        assert len(logs) == 1
        assert logs[0].record_id == 42


class TestChangeLogPage:
    """Тесты для страницы дашборда change_log.py."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        entries = [
            ChangeLog(
                table_name="products",
                record_id=1,
                action="INSERT",
                new_values='{"name": "CPU 1", "price": 10000}',
            ),
            ChangeLog(
                table_name="products",
                record_id=2,
                action="UPDATE",
                old_values='{"price": 20000}',
                new_values='{"price": 25000}',
            ),
            ChangeLog(
                table_name="models",
                record_id=1,
                action="DELETE",
                old_values='{"name": "Model 1"}',
            ),
        ]
        for e in entries:
            self.db.add(e)
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_render_with_logs(self):
        """Рендеринг страницы с записями в логе."""
        from dashboard.pages.change_log import render

        with patch("dashboard.pages.change_log.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.selectbox.side_effect = ["Все", "Все", 100, "—"]
            mock_st.info = MagicMock()
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = MagicMock()
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()
            mock_st.caption = MagicMock()

            render(self.db)

            # Проверяем, что dataframe вызывался для отображения таблицы логов
            assert mock_st.dataframe.call_count >= 1

    def test_render_empty_log(self):
        """Рендеринг когда лог пуст."""
        from dashboard.pages.change_log import render

        # Удаляем все записи
        self.db.query(ChangeLog).delete()
        self.db.commit()

        with patch("dashboard.pages.change_log.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.selectbox.side_effect = ["Все", "Все", 100, "Все"]
            mock_st.info = MagicMock()
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = MagicMock()
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()
            mock_st.caption = MagicMock()

            render(self.db)

            # Должно быть сообщение "Нет записей в аудит-логе."
            mock_st.info.assert_called()