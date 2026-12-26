"""
Тесты для dashboard/pages/tables.py — пропущенные пути.
Покрывают экспорт в Excel, удаление с подтверждением, навигацию пагинации.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, PropertyMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dashboard.pages.tables import render_table_with_data_editor
from dnsight.core.database import Base
from dnsight.core.models import Product, ProductType


def _make_db():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    SessionFactory = sessionmaker(bind=engine)
    db = SessionFactory()
    db.execute(text("PRAGMA busy_timeout = 30000"))

    pt = ProductType(name="TestType")
    db.add(pt)
    db.flush()
    for i in range(3):
        p = Product(
            type_id=pt.id, name=f"Product {i}",
            url=f"https://example.com/product-{i}",
        )
        db.add(p)
    db.commit()
    return db


def _base_patches():
    mock_cols = [MagicMock(), MagicMock(), MagicMock()]
    mock_editor_df = MagicMock()
    mock_mask = MagicMock()
    mock_mask.any.return_value = False
    mock_editor_df.__getitem__ = lambda self, key: mock_mask
    mock_editor_df.loc = MagicMock()
    mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
    mock_editor_df.loc.__getitem__.return_value.tolist = list
    mock_editor_df.columns = ["id", "name"]

    patches = [
        patch("dashboard.pages.tables.st.markdown"),
        patch("dashboard.pages.tables.st.subheader"),
        patch("dashboard.pages.tables.st.info"),
        patch("dashboard.pages.tables.st.warning"),
        patch("dashboard.pages.tables.st.error"),
        patch("dashboard.pages.tables.st.success"),
        patch("dashboard.pages.tables.st.columns", side_effect=lambda n: [MagicMock() for _ in range(len(n) if isinstance(n, list) else n)]),
        patch("dashboard.pages.tables.st.button", return_value=False),
        patch("dashboard.pages.tables.st.text_input", return_value=""),
        patch("dashboard.pages.tables.st.data_editor", return_value=mock_editor_df),
        patch("dashboard.pages.tables.st.download_button"),
        patch("dashboard.pages.tables.st.selectbox", return_value=25),
        patch("dashboard.pages.tables.st.caption"),
        patch("dashboard.pages.tables.st.rerun"),
    ]
    for p in patches:
        p.start()
    return mock_cols, mock_editor_df


class TestExportExcel:
    def test_export_excel(self):
        db = _make_db()
        _base_patches()
        try:
            with (
                patch("dashboard.pages.tables.get_table_count", return_value=3),
                patch("dashboard.pages.tables.get_table_data", return_value=[
                    {"id": 1, "name": "Product 0"},
                    {"id": 2, "name": "Product 1"},
                    {"id": 3, "name": "Product 2"},
                ]),
            ):
                render_table_with_data_editor(db, "products", "id", ["id", "name"])
        finally:
            patch.stopall()
            db.close()


class TestDeleteByIdConfirm:
    def _make_mock_st(self, button_effects, text_input_value="1"):
        mock_session_state = MagicMock()
        mock_session_state.get = lambda key, default=None: {
            "page_products": 1,
            "page_size_products": 25,
        }.get(key, default)
        mock_session_state.__getitem__ = lambda self, key: {
            "page_products": 1,
            "page_size_products": 25,
        }.get(key, 1)
        mock_session_state.__setitem__ = MagicMock()
        mock_session_state.__contains__ = lambda self, key: key in {
            "page_products", "page_size_products",
        }
        type(mock_st := MagicMock()).session_state = PropertyMock(
            return_value=mock_session_state
        )

        mock_st.button.side_effect = list(button_effects)
        mock_st.columns.side_effect = lambda n: [MagicMock() for _ in range(n)]
        mock_st.data_editor.return_value = MagicMock()
        mock_st.data_editor.return_value.__getitem__ = MagicMock(
            return_value=MagicMock()
        )
        mock_st.data_editor.return_value.loc = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__ = MagicMock(
            return_value=MagicMock()
        )
        mock_st.data_editor.return_value.loc.__getitem__.return_value.tolist = list
        mock_st.text_input.return_value = text_input_value
        mock_st.warning = MagicMock()
        return mock_st

    def test_delete_by_id_confirm_yes(self):
        db = _make_db()
        button_effects = [False] * 30
        button_effects[1] = True   # "Удалить по ID"
        button_effects[2] = True   # "Да, удалить"
        mock_st = self._make_mock_st(button_effects, "1")

        patches = [
            patch("dashboard.pages.tables.st", mock_st),
            patch("dashboard.pages.tables.get_table_count", return_value=0),
            patch("dashboard.pages.tables.get_table_data", return_value=[]),
            patch("dashboard.pages.tables.render_delete_confirmation"),
        ]
        for p in patches:
            p.start()

        try:
            render_table_with_data_editor(db, "products", "id", ["id", "name"])
        finally:
            patch.stopall()
            db.close()

    def test_delete_by_id_confirm_no(self):
        db = _make_db()
        button_effects = [False] * 30
        button_effects[1] = True   # "Удалить по ID"
        button_effects[3] = True   # "Отмена"
        mock_st = self._make_mock_st(button_effects, "1")

        patches = [
            patch("dashboard.pages.tables.st", mock_st),
            patch("dashboard.pages.tables.get_table_count", return_value=0),
            patch("dashboard.pages.tables.get_table_data", return_value=[]),
            patch("dashboard.pages.tables.render_delete_confirmation"),
        ]
        for p in patches:
            p.start()

        try:
            render_table_with_data_editor(db, "products", "id", ["id", "name"])
        finally:
            patch.stopall()
            db.close()


class TestPaginationPrev:
    def test_pagination_prev_button(self):
        db = _make_db()
        mock_session_state = MagicMock()
        mock_session_state.get = lambda key, default=None: {
            "page_products": 2,
            "page_size_products": 25,
        }.get(key, default)
        mock_session_state.__getitem__ = lambda self, key: {
            "page_products": 2,
            "page_size_products": 25,
        }.get(key, 1)
        mock_session_state.__setitem__ = MagicMock()
        mock_session_state.__contains__ = lambda self, key: key in {
            "page_products", "page_size_products",
        }
        type(mock_st := MagicMock()).session_state = PropertyMock(
            return_value=mock_session_state
        )

        button_effects = [False] * 20
        button_effects[2] = True
        mock_st.button.side_effect = button_effects
        mock_st.columns.side_effect = lambda n: [
            MagicMock() for _ in range(n if isinstance(n, int) else len(n))
        ]
        mock_st.data_editor.return_value = MagicMock()
        mock_mask = MagicMock()
        mock_mask.any.return_value = False
        mock_st.data_editor.return_value.__getitem__ = lambda self, key: mock_mask
        mock_st.data_editor.return_value.loc = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__ = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__.return_value.tolist = list
        mock_st.selectbox.return_value = 25

        patches = [
            patch("dashboard.pages.tables.st", mock_st),
            patch("dashboard.pages.tables.get_table_count", return_value=100),
            patch("dashboard.pages.tables.get_table_data", return_value=[
                {"id": 1, "name": "Product 0"},
            ]),
        ]
        for p in patches:
            p.start()

        try:
            render_table_with_data_editor(db, "products", "id", ["id", "name"])
            setitem_calls = mock_session_state.__setitem__.call_args_list
            page_calls = [c for c in setitem_calls if c[0][0] == "page_products"]
            assert len(page_calls) >= 1
            assert page_calls[-1][0][1] == 1
        finally:
            patch.stopall()
            db.close()


class TestPaginationPageSize:
    def test_pagination_change_page_size(self):
        db = _make_db()
        mock_session_state = MagicMock()
        mock_session_state.get = lambda key, default=None: {
            "page_products": 1,
            "page_size_products": 25,
        }.get(key, default)
        mock_session_state.__getitem__ = lambda self, key: {
            "page_products": 1,
            "page_size_products": 25,
        }.get(key, 1)
        mock_session_state.__setitem__ = MagicMock()
        mock_session_state.__contains__ = lambda self, key: key in {
            "page_products", "page_size_products",
        }
        type(mock_st := MagicMock()).session_state = PropertyMock(
            return_value=mock_session_state
        )

        mock_st.button.return_value = False
        mock_st.columns.side_effect = lambda n: [
            MagicMock() for _ in range(n if isinstance(n, int) else len(n))
        ]
        mock_st.data_editor.return_value = MagicMock()
        mock_mask = MagicMock()
        mock_mask.any.return_value = False
        mock_st.data_editor.return_value.__getitem__ = lambda self, key: mock_mask
        mock_st.data_editor.return_value.loc = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__ = MagicMock()
        mock_st.data_editor.return_value.loc.__getitem__.return_value.tolist = list
        mock_st.selectbox.return_value = 50

        patches = [
            patch("dashboard.pages.tables.st", mock_st),
            patch("dashboard.pages.tables.get_table_count", return_value=100),
            patch("dashboard.pages.tables.get_table_data", return_value=[
                {"id": 1, "name": "Product 0"},
            ]),
        ]
        for p in patches:
            p.start()

        try:
            render_table_with_data_editor(db, "products", "id", ["id", "name"])
            setitem_calls = mock_session_state.__setitem__.call_args_list
            size_calls = [c for c in setitem_calls if c[0][0] == "page_size_products"]
            assert len(size_calls) >= 1
            assert size_calls[-1][0][1] == 50
        finally:
            patch.stopall()
            db.close()