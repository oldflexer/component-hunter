"""
Тесты для dashboard/pages/product_status.py с реальной in-memory БД.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dashboard.pages.product_status import render
from dnsight.core.database import Base
from dnsight.core.models import Product, ProductType, PriceHistory


def _make_db():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    SessionFactory = sessionmaker(bind=engine)
    db = SessionFactory()
    db.execute(text("PRAGMA busy_timeout = 30000"))

    pt_cpu = ProductType(name="CPU")
    pt_gpu = ProductType(name="GPU")
    db.add_all([pt_cpu, pt_gpu])
    db.flush()

    for i in range(5):
        p = Product(
            type_id=pt_cpu.id, name=f"CPU {i}",
            url=f"https://example.com/cpu-{i}", is_active=True,
        )
        db.add(p)
        db.flush()
        ph = PriceHistory(product_id=p.id, price=10000 + i * 1000)
        db.add(ph)
    for i in range(3):
        p = Product(
            type_id=pt_gpu.id, name=f"GPU {i}",
            url=f"https://example.com/gpu-{i}", is_active=False,
        )
        db.add(p)
    db.commit()
    return db


def _mock_streamlit(selectbox_values=None):
    """Моки Streamlit с гибкими колонками и selectbox."""
    def columns_side_effect(n):
        return [MagicMock() for _ in range(n)]

    selectbox_call_count = [0]
    if selectbox_values is None:
        selectbox_values = ["Все"]

    def selectbox_side_effect(*args, **kwargs):
        idx = selectbox_call_count[0]
        selectbox_call_count[0] += 1
        if idx < len(selectbox_values):
            return selectbox_values[idx]
        return selectbox_values[-1]

    mock_editor_df = MagicMock()
    mock_editor_df.__getitem__ = MagicMock(return_value=MagicMock())
    mock_editor_df.loc = MagicMock()
    mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
    mock_editor_df.loc.__getitem__.return_value.tolist = MagicMock(return_value=[])
    mock_editor_df.columns = [""]

    patches = [
        patch("streamlit.markdown"),
        patch("streamlit.subheader"),
        patch("streamlit.dataframe"),
        patch("streamlit.columns", side_effect=columns_side_effect),
        patch("streamlit.selectbox", side_effect=selectbox_side_effect),
        patch("streamlit.info"),
        patch("streamlit.caption"),
        patch("streamlit.button", return_value=False),
        patch("streamlit.warning"),
        patch("streamlit.error"),
        patch("streamlit.success"),
        patch("streamlit.data_editor", return_value=mock_editor_df),
    ]
    for p in patches:
        p.start()


def _stop_mocks():
    patch.stopall()


class TestRenderWithRealDb:
    def test_render_with_real_db(self):
        db = _make_db()
        _mock_streamlit()
        try:
            render(db)
        finally:
            _stop_mocks()
            db.close()

    def test_render_no_products(self):
        db = _make_db()
        db.query(Product).delete()
        db.commit()
        _mock_streamlit()
        try:
            with patch("streamlit.info") as mock_info:
                render(db)
                assert mock_info.called
        finally:
            _stop_mocks()
            db.close()

    def test_render_filter_by_category(self):
        db = _make_db()
        _mock_streamlit(selectbox_values=["GPU", "Все", "Все"])
        try:
            render(db)
        finally:
            _stop_mocks()
            db.close()

    def test_render_filter_by_status_active(self):
        db = _make_db()
        _mock_streamlit(selectbox_values=["Все", "Активные", "Все"])


class TestMassActionsWithRealDb:
    def setup_method(self):
        engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=engine)
        SessionFactory = sessionmaker(bind=engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt_cpu = ProductType(name="CPU")
        self.db.add(self.pt_cpu)
        self.db.flush()
        for i in range(3):
            p = Product(
                type_id=self.pt_cpu.id, name=f"CPU {i}",
                url=f"https://example.com/cpu-{i}", is_active=True,
            )
            self.db.add(p)
            self.db.flush()
            ph = PriceHistory(product_id=p.id, price=10000 + i * 1000)
            self.db.add(ph)
        self.db.commit()

    def teardown_method(self):
        self.db.close()

    def _mock_streamlit_with_selection(self, selected_ids=None, button_side_effects=None):
        if selected_ids is None:
            selected_ids = []
        if button_side_effects is None:
            button_side_effects = [False] * 10

        def columns_side_effect(n):
            return [MagicMock() for _ in range(n)]

        button_call_count = [0]
        def button_side_effect(*args, **kwargs):
            idx = button_call_count[0]
            button_call_count[0] += 1
            if idx < len(button_side_effects):
                return button_side_effects[idx]
            return False

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
        mock_editor_df = MagicMock()
        mock_mask = MagicMock()
        mock_mask.any.return_value = len(selected_ids) > 0
        mock_editor_df.__getitem__ = MagicMock(return_value=mock_mask)
        mock_editor_df.loc = MagicMock()
        mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc.__getitem__.return_value.tolist = MagicMock(
            return_value=selected_ids
        )
        mock_editor_df.columns = [""]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.dataframe"),
            patch("streamlit.columns", side_effect=columns_side_effect),
            patch(
                "streamlit.selectbox",
                side_effect=lambda *args, **kwargs: (
                    args[1][0] if args and len(args) > 1 else "Все"
                ),
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch("streamlit.button", side_effect=button_side_effect),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]
        for p in patches:
            p.start()

    def _stop_mocks(self):
        patch.stopall()

    def test_mass_activate(self):
        self.db.query(Product).update({Product.is_active: False})
        self.db.commit()
        self._mock_streamlit_with_selection(
            selected_ids=[1, 2],
            button_side_effects=[False, True, False, False, False],
        )
        try:
            render(self.db)
        finally:
            self._stop_mocks()

    def test_mass_deactivate(self):
        self._mock_streamlit_with_selection(
            selected_ids=[1, 2],
            button_side_effects=[False, False, True, False, False],
        )
        try:
            render(self.db)
        finally:
            self._stop_mocks()

    def test_mass_delete_confirm_yes(self):
        self._mock_streamlit_with_selection(
            selected_ids=[1, 2],
            button_side_effects=[False, False, True, False, False, False, False, True],
        )
        try:
            render(self.db)
        finally:
            self._stop_mocks()

    def test_mass_delete_confirm_no(self):
        self._mock_streamlit_with_selection(
            selected_ids=[1, 2],
            button_side_effects=[False, False, True, False, False, False, False, False, True],
        )
        try:
            render(self.db)
            count = self.db.query(Product).count()
            assert count == 3
        finally:
            self._stop_mocks()

    def test_quick_activate_all(self):
        self.db.query(Product).update({Product.is_active: False})
        self.db.commit()
        self._mock_streamlit_with_selection(
            selected_ids=[],
            button_side_effects=[False, False, False, False, True, False],
        )
        try:
            render(self.db)
        finally:
            self._stop_mocks()

    def test_quick_deactivate_all(self):
        self._mock_streamlit_with_selection(
            selected_ids=[],
            button_side_effects=[False, False, False, False, False, True],
        )
        try:
            render(self.db)
        finally:
            self._stop_mocks()

    def test_render_filter_by_status_inactive(self):
        db = _make_db()
        _mock_streamlit(selectbox_values=["Все", "Неактивные", "Все"])
        try:
            render(db)
        finally:
            _stop_mocks()
            db.close()

    def test_render_filter_by_price_has_price(self):
        db = _make_db()
        _mock_streamlit(selectbox_values=["Все", "Все", "Есть цена"])
        try:
            render(db)
        finally:
            _stop_mocks()
            db.close()

    def test_render_filter_by_price_no_price(self):
        db = _make_db()
        _mock_streamlit(selectbox_values=["Все", "Все", "Нет цены"])
        try:
            render(db)
        finally:
            _stop_mocks()
            db.close()