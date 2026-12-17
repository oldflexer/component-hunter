"""
Тесты для dashboard/pages/diagnostics.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.diagnostics import get_diagnostic_data


class TestGetDiagnosticData:
    """Тесты для get_diagnostic_data."""

    def test_returns_empty_lists_when_no_products(self):
        """Возвращает пустые списки когда нет продуктов."""
        with patch("dashboard.pages.diagnostics.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            # Настраиваем side_effect для db.query - разные моки для разных вызовов
            mock_query_attrs = MagicMock()
            mock_query_attrs.filter.return_value.all.return_value = []
            mock_query_models = MagicMock()
            mock_query_models.filter_by.return_value.first.return_value = None
            mock_query_price = MagicMock()
            mock_query_price.distinct.return_value.all.return_value = []
            mock_query_no_price = MagicMock()
            mock_query_no_price.filter.return_value.all.return_value = []

            db.query.side_effect = [
                mock_query_attrs,  # Product.query.filter(...).all() - без атрибутов
                mock_query_models,  # Model.query.filter_by(...).first() - есть ли модели
                mock_query_price,  # PriceHistory.query.distinct().all() - продукты с ценой
                mock_query_no_price,  # Product.query.filter(...).all() - без цены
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