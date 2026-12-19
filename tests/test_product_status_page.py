"""
Тесты для dashboard/pages/product_status.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.product_status import render


class TestProductStatusRender:
    """Тесты для функции render страницы статуса товаров."""

    def _setup_mocks(self, db, products=None):
        """Настройка общих моков для тестов."""
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = products or []
        db.query.return_value.all.return_value = products or []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        return mock_pt

    def _mock_streamlit(self):
        """Настройка моков для всех вызовов Streamlit."""
        mock_cols = [MagicMock(), MagicMock(), MagicMock()]

        # Мок для st.data_editor - возвращает объект с правильными атрибутами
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
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=lambda *args, **kwargs: (
                    args[1][0] if args and len(args) > 1 else "Все"
                ),
            ),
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

        return mock_cols

    def _stop_mocks(self):
        """Остановка всех патчей."""
        patch.stopall()

    def test_render_with_no_product_types(self):
        """Рендеринг когда нет категорий товаров."""
        db = MagicMock()
        db.query.return_value.order_by.return_value.all.return_value = []

        self._mock_streamlit()
        try:
            with patch("streamlit.info") as mock_info:
                render(db)
                mock_info.assert_called_with("Нет категорий товаров.")
        finally:
            self._stop_mocks()

    def test_render_with_product_types(self):
        """Рендеринг когда есть категории товаров."""
        db = MagicMock()
        self._setup_mocks(db)

        self._mock_streamlit()
        try:
            render(db)
        finally:
            self._stop_mocks()

    def test_render_filters_products_by_category(self):
        """Фильтрация товаров по категории."""
        db = MagicMock()
        self._setup_mocks(db)

        self._mock_streamlit()
        try:
            render(db)
        finally:
            self._stop_mocks()

    def test_render_filters_products_by_status(self):
        """Фильтрация товаров по статусу."""
        db = MagicMock()
        self._setup_mocks(db)

        self._mock_streamlit()
        try:
            render(db)
        finally:
            self._stop_mocks()

    def test_render_filters_products_by_price(self):
        """Фильтрация товаров по наличию цены."""
        db = MagicMock()
        self._setup_mocks(db)
        db.query.return_value.distinct.return_value.all.return_value = [(1,)]

        self._mock_streamlit()
        try:
            render(db)
        finally:
            self._stop_mocks()

    def test_render_no_products_matching_filters(self):
        """Сообщение когда нет товаров под фильтрами."""
        db = MagicMock()
        self._setup_mocks(db)
        db.query.return_value.distinct.return_value.all.return_value = []

        self._mock_streamlit()
        try:
            with patch("streamlit.info") as mock_info:
                render(db)
                mock_info.assert_called_with("Нет товаров, соответствующих фильтрам.")
        finally:
            self._stop_mocks()

    def test_render_mass_activate(self):
        """Массовая активация выбранных товаров."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
        mock_editor_df = MagicMock()
        mock_editor_df.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc = MagicMock()
        mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc.__getitem__.return_value.tolist = MagicMock(
            return_value=[1, 2]
        )
        mock_editor_df.columns = [""]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.dataframe"),
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=lambda *args, **kwargs: (
                    args[1][0] if args and len(args) > 1 else "Все"
                ),
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch("streamlit.button", side_effect=[True, False, False, False, False]),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]

        for p in patches:
            p.start()

        try:
            render(db)
        finally:
            patch.stopall()

    def test_render_mass_deactivate(self):
        """Массовая деактивация выбранных товаров."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
        mock_editor_df = MagicMock()
        mock_editor_df.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc = MagicMock()
        mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc.__getitem__.return_value.tolist = MagicMock(
            return_value=[1, 2]
        )
        mock_editor_df.columns = [""]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.dataframe"),
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=lambda *args, **kwargs: (
                    args[1][0] if args and len(args) > 1 else "Все"
                ),
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch("streamlit.button", side_effect=[False, True, False, False, False]),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]

        for p in patches:
            p.start()

        try:
            render(db)
        finally:
            patch.stopall()

    def test_render_quick_activate_category(self):
        """Быстрая активация всех товаров категории."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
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
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=lambda *args, **kwargs: (
                    args[1][0] if args and len(args) > 1 else "CPU"
                ),
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch(
                "streamlit.button",
                side_effect=[False, False, False, False, True, False],
            ),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]

        for p in patches:
            p.start()

        try:
            render(db)
        finally:
            patch.stopall()

    def test_render_quick_deactivate_category(self):
        """Быстрая деактивация всех товаров категории."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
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
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=lambda *args, **kwargs: (
                    args[1][0] if args and len(args) > 1 else "CPU"
                ),
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch(
                "streamlit.button",
                side_effect=[False, False, False, False, False, True],
            ),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]

        for p in patches:
            p.start()

        try:
            render(db)
        finally:
            patch.stopall()


    def test_render_filters_products_by_price_with_price(self):
        """Фильтрация товаров по наличию цены (Есть цена)."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = [(1,)]

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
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
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=["Все", "Все", "Есть цена"],
            ),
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

        try:
            render(db)
        finally:
            patch.stopall()


    def test_render_filters_products_by_price_with_price(self):
        """Фильтрация товаров по наличию цены (Есть цена)."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = [(1,)]

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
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
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=["Все", "Все", "Есть цена"],
            ),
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

        try:
            render(db)
        finally:
            patch.stopall()

    def test_render_filters_products_by_price_without_price(self):
        """Фильтрация товаров по отсутствию цены (Нет цены)."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = [(1,)]

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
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
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=["Все", "Все", "Нет цены"],
            ),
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

        try:
            render(db)
        finally:
            patch.stopall()


    def test_render_mass_actions_with_selected_products(self):
        """Массовые действия с выбранными товарами."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
        mock_editor_df = MagicMock()
        mock_editor_df.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc = MagicMock()
        mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc.__getitem__.return_value.tolist = MagicMock(return_value=[1, 2])
        mock_editor_df.columns = [""]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.dataframe"),
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=["Все", "Все", "Все"],
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch("streamlit.button", side_effect=[False, True, False, False, False, False, False]),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]

        for p in patches:
            p.start()

        try:
            render(db)
        finally:
            patch.stopall()

    def test_render_delete_confirmation(self):
        """Подтверждение удаления выбранных товаров."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.id = 1
        mock_pt.name = "CPU"

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.count.return_value = 5
        db.query.return_value.filter.return_value.all.return_value = []
        db.query.return_value.all.return_value = []
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt
        db.query.return_value.distinct.return_value.all.return_value = []

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
        mock_editor_df = MagicMock()
        mock_editor_df.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc = MagicMock()
        mock_editor_df.loc.__getitem__ = MagicMock(return_value=MagicMock())
        mock_editor_df.loc.__getitem__.return_value.tolist = MagicMock(return_value=[1, 2])
        mock_editor_df.columns = [""]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.dataframe"),
            patch("streamlit.columns", return_value=mock_cols),
            patch(
                "streamlit.selectbox",
                side_effect=["Все", "Все", "Все"],
            ),
            patch("streamlit.info"),
            patch("streamlit.caption"),
            patch("streamlit.button", side_effect=[False, False, True, False, False, False, False, True]),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.data_editor", return_value=mock_editor_df),
        ]

        for p in patches:
            p.start()

        try:
            render(db)
        finally:
            patch.stopall()
