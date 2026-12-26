"""
Тесты для dashboard/pages/diagnostics.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.diagnostics import get_diagnostic_data, render


class TestGetDiagnosticData:
    """Тесты для get_diagnostic_data."""

    def test_returns_empty_lists_when_no_products(self):
        """Возвращает пустые списки когда нет продуктов."""
        with patch("dashboard.pages.diagnostics.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_query_attrs = MagicMock()
            mock_query_attrs.filter.return_value.all.return_value = []
            mock_query_models = MagicMock()
            mock_query_models.filter_by.return_value.first.return_value = None
            mock_query_price = MagicMock()
            mock_query_price.distinct.return_value.all.return_value = []
            mock_query_no_price = MagicMock()
            mock_query_no_price.filter.return_value.all.return_value = []

            db.query.side_effect = [
                mock_query_attrs,
                mock_query_models,
                mock_query_price,
                mock_query_no_price,
            ]

            result = get_diagnostic_data("CPU", 1)
            assert result["no_attrs"] == []
            assert result["no_scores"] == []
            assert result["no_price"] == []

    def test_returns_products_without_attrs(self):
        """Возвращает продукты без атрибутов."""
        with patch("dashboard.pages.diagnostics.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_product = MagicMock()
            mock_product.id = 1
            mock_product.name = "Test CPU"
            mock_product.url = "https://example.com"

            mock_query_attrs = MagicMock()
            mock_query_attrs.filter.return_value.all.return_value = [mock_product]
            mock_query_models = MagicMock()
            mock_query_models.filter_by.return_value.first.return_value = None
            mock_query_price = MagicMock()
            mock_query_price.distinct.return_value.all.return_value = []
            mock_query_no_price = MagicMock()
            mock_query_no_price.filter.return_value.all.return_value = []

            db.query.side_effect = [
                mock_query_attrs,
                mock_query_models,
                mock_query_price,
                mock_query_no_price,
            ]

            result = get_diagnostic_data("CPU", 1)
            assert len(result["no_attrs"]) == 1
            assert result["no_attrs"][0] == (1, "Test CPU", "https://example.com")

    def test_returns_products_without_scores(self):
        """Возвращает продукты без скоров."""
        with patch("dashboard.pages.diagnostics.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_product = MagicMock()
            mock_product.id = 1
            mock_product.name = "Test CPU"
            mock_product.url = "https://example.com"
            mock_product.model.name = "Test Model"

            mock_model = MagicMock()

            mock_query_attrs = MagicMock()
            mock_query_attrs.filter.return_value.all.return_value = []
            mock_query_models = MagicMock()
            mock_query_models.filter_by.return_value.first.return_value = mock_model
            mock_query_scores = MagicMock()
            mock_query_scores.distinct.return_value.all.return_value = []
            mock_query_no_scores = MagicMock()
            mock_query_no_scores.filter.return_value.all.return_value = [mock_product]
            mock_query_price = MagicMock()
            mock_query_price.distinct.return_value.all.return_value = []
            mock_query_no_price = MagicMock()
            mock_query_no_price.filter.return_value.all.return_value = []

            db.query.side_effect = [
                mock_query_attrs,
                mock_query_models,
                mock_query_scores,
                mock_query_no_scores,
                mock_query_price,
                mock_query_no_price,
            ]

            result = get_diagnostic_data("CPU", 1)
            assert len(result["no_scores"]) == 1

    def test_returns_products_without_price(self):
        """Возвращает продукты без цены."""
        with patch("dashboard.pages.diagnostics.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_product = MagicMock()
            mock_product.id = 1
            mock_product.name = "Test CPU"
            mock_product.url = "https://example.com"

            mock_query_attrs = MagicMock()
            mock_query_attrs.filter.return_value.all.return_value = []
            mock_query_models = MagicMock()
            mock_query_models.filter_by.return_value.first.return_value = None
            mock_query_price = MagicMock()
            mock_query_price.distinct.return_value.all.return_value = [(1,)]
            mock_query_no_price = MagicMock()
            mock_query_no_price.filter.return_value.all.return_value = [mock_product]

            db.query.side_effect = [
                mock_query_attrs,
                mock_query_models,
                mock_query_price,
                mock_query_no_price,
            ]

            result = get_diagnostic_data("CPU", 1)
            assert len(result["no_price"]) == 1
            assert result["no_price"][0] == (1, "Test CPU", "https://example.com")


import pandas as pd


class TestRenderProblemTable:
    """Тесты для render_problem_table."""

    @patch("dashboard.pages.diagnostics.st")
    def test_empty_dataframe_shows_success(self, mock_st):
        """Пустой DataFrame вызывает st.success и ранний возврат."""
        mock_st.session_state = {}
        mock_st.columns.return_value = [MagicMock(), MagicMock()]

        from sqlalchemy.orm import Session

        from dashboard.pages.diagnostics import render_problem_table

        db = MagicMock(spec=Session)
        df = pd.DataFrame(columns=["ID", "Name", "URL"])

        render_problem_table(db, "Test Title", df, [], "test_suffix")

        mock_st.success.assert_called_once()
        assert "проблем нет" in mock_st.success.call_args[0][0]

    @patch("dashboard.pages.diagnostics.st")
    def test_non_empty_dataframe_renders_editor(self, mock_st):
        """Непустой DataFrame рендерит data_editor."""
        mock_st.session_state = {}
        mock_st.columns.return_value = [MagicMock(), MagicMock()]

        edited_df = pd.DataFrame(
            {
                "Удалить": [False, False],
                "ID": [1, 2],
                "Name": ["A", "B"],
                "URL": ["u1", "u2"],
            }
        )
        mock_st.data_editor.return_value = edited_df
        mock_st.button.return_value = False

        from sqlalchemy.orm import Session

        from dashboard.pages.diagnostics import render_problem_table

        db = MagicMock(spec=Session)
        df = pd.DataFrame({"ID": [1, 2], "Name": ["A", "B"], "URL": ["u1", "u2"]})

        render_problem_table(db, "Test Title", df, [1, 2], "test_suffix")

        mock_st.data_editor.assert_called_once()
        mock_st.button.assert_called()

    @patch("dashboard.pages.diagnostics.st")
    def test_no_selection_shows_info(self, mock_st):
        """Без выбранных строк показывает st.info."""
        mock_st.session_state = {}
        mock_st.columns.return_value = [MagicMock(), MagicMock()]

        edited_df = pd.DataFrame(
            {
                "Удалить": [False, False],
                "ID": [1, 2],
                "Name": ["A", "B"],
                "URL": ["u1", "u2"],
            }
        )
        mock_st.data_editor.return_value = edited_df
        mock_st.button.return_value = True

        from sqlalchemy.orm import Session

        from dashboard.pages.diagnostics import render_problem_table

        db = MagicMock(spec=Session)
        df = pd.DataFrame({"ID": [1, 2], "Name": ["A", "B"], "URL": ["u1", "u2"]})

        render_problem_table(db, "Test Title", df, [1, 2], "test_suffix")

        mock_st.info.assert_called_with("Нет выбранных товаров.")


class TestRenderDiagnostics:
    """Тесты для функции render страницы диагностики."""

    @patch("dashboard.pages.diagnostics.st")
    @patch("dashboard.pages.diagnostics.ThreadPoolExecutor")
    def test_render_no_product_types(self, mock_executor, mock_st):
        """Рендеринг когда нет типов продуктов."""
        db = MagicMock()
        db.query.return_value.order_by.return_value.all.return_value = []

        mock_st.columns.return_value = [MagicMock(), MagicMock()]

        with patch("dashboard.pages.diagnostics.render_problem_table"):
            render(db)
            mock_st.info.assert_called_with("Нет данных о типах продуктов в БД.")

    @patch("dashboard.pages.diagnostics.st")
    @patch("dashboard.pages.diagnostics.ThreadPoolExecutor")
    def test_render_with_product_types(self, mock_executor, mock_st):
        """Рендеринг когда есть типы продуктов."""
        db = MagicMock()
        mock_pt = MagicMock()
        mock_pt.name = "CPU"
        mock_pt.id = 1

        db.query.return_value.order_by.return_value.all.return_value = [mock_pt]
        db.query.return_value.filter_by.return_value.first.return_value = mock_pt

        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.tabs.return_value = [MagicMock()]
        mock_st.button.return_value = False

        mock_executor.return_value.__enter__.return_value.submit.return_value.result.return_value = {
            "no_attrs": [],
            "no_scores": [],
            "no_price": [],
        }

        with patch("dashboard.pages.diagnostics.render_problem_table"):
            render(db)
            mock_st.markdown.assert_called()
            mock_st.tabs.assert_called()
