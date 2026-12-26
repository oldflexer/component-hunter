"""
Тесты для dashboard/pages/queries.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.queries import get_component_data, render_table


class TestGetComponentData:
    """Тесты для get_component_data."""

    def setup_method(self):
        self.db = MagicMock()
        self.mock_type = MagicMock()
        self.mock_type.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = (
            self.mock_type
        )

    def test_returns_empty_list_when_type_not_found(self):
        """Возвращает пустой список когда тип не найден."""
        self.db.query.return_value.filter_by.return_value.first.return_value = None
        result = get_component_data(self.db, "NonExistent")
        assert result == []

    def test_returns_empty_list_when_no_products(self):
        """Возвращает пустой список когда нет продуктов."""
        self.db.query.return_value.filter_by.return_value.all.return_value = []
        result = get_component_data(self.db, "CPU")
        assert result == []

    def test_returns_product_data(self):
        """Возвращает данные продуктов."""
        self.db.query.return_value.filter_by.return_value.all.return_value = []

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.model_id = 1
        mock_product.name = "Test Product"
        mock_product.product_type.name = "CPU"

        self.db.query.return_value.filter_by.return_value.all.return_value = [
            mock_product
        ]
        self.db.query.return_value.filter.return_value.distinct.return_value.all.return_value = []
        self.db.query.return_value.filter.return_value.filter.return_value.distinct.return_value.all.return_value = []

        result = get_component_data(self.db, "CPU")
        assert len(result) == 1
        assert result[0]["product_name"] == "Test Product"

    def test_excludes_products_without_price(self):
        """Исключает продукты без цены."""
        self.db.query.return_value.filter_by.return_value.all.return_value = []

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.model_id = 1
        mock_product.name = "Test Product"
        mock_product.product_type.name = "CPU"

        self.db.query.return_value.filter_by.return_value.all.return_value = [
            mock_product
        ]
        self.db.query.return_value.filter.return_value.distinct.return_value.all.return_value = []
        self.db.query.return_value.filter.return_value.filter.return_value.distinct.return_value.all.return_value = []

        with patch("dashboard.pages.queries.get_last_price", return_value=None):
            result = get_component_data(self.db, "CPU")
            assert result == []


class TestRenderTable:
    """Тесты для render_table."""

    def test_shows_info_when_no_data(self):
        """Показывает информацию когда нет данных."""
        with patch("streamlit.info") as mock_info:
            render_table([], "CPU")
            mock_info.assert_called_with("Нет данных для CPU.")

    def test_renders_dataframe_when_data_exists(self):
        """Рендерит DataFrame когда есть данные."""
        data = [
            {
                "product_name": "CPU 1",
                "model_name": "Model 1",
                "score": 1000.0,
                "price": 5000.0,
                "benefit": 0.2,
            },
            {
                "product_name": "CPU 2",
                "model_name": "Model 2",
                "score": 2000.0,
                "price": 10000.0,
                "benefit": 0.2,
            },
        ]
        with patch("streamlit.dataframe") as mock_df:
            render_table(data, "CPU")
            mock_df.assert_called_once()
