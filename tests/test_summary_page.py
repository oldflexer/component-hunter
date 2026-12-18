"""
Тесты для dashboard/pages/summary.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.summary import get_current_and_prev_avg


class TestGetCurrentAndPrevAvg:
    """Тесты для get_current_and_prev_avg."""

    def test_returns_none_when_type_not_found(self):
        """Возвращает None когда тип продукта не найден."""
        with patch("dashboard.pages.summary.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db
            db.query.return_value.filter_by.return_value.first.return_value = None

            result = get_current_and_prev_avg("NonExistent")
            assert result is None

    def test_returns_empty_stats_when_no_products(self):
        """Возвращает пустую статистику когда нет продуктов."""
        with patch("dashboard.pages.summary.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_type = MagicMock()
            mock_type.id = 1
            db.query.return_value.filter_by.return_value.first.return_value = mock_type
            db.query.return_value.filter_by.return_value.all.return_value = []

            result = get_current_and_prev_avg("CPU")
            assert result is not None
            assert result["product_count"] == 0
            assert result["price_now"] == 0.0
            assert result["price_prev"] == 0.0
            assert result["score_now"] == 0.0
            assert result["benefit_now"] == 0.0

    def test_returns_stats_with_products(self):
        """Возвращает статистику когда есть продукты."""
        with patch("dashboard.pages.summary.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_type = MagicMock()
            mock_type.id = 1

            mock_product = MagicMock()
            mock_product.id = 1
            mock_product.model_id = 1

            # Моки для разных вызовов db.query()
            mock_query_type = MagicMock()
            mock_query_type.filter_by.return_value.first.return_value = mock_type
            mock_query_type.filter_by.return_value.all.return_value = [mock_product]

            mock_query_products = MagicMock()
            mock_query_products.filter_by.return_value.all.return_value = [mock_product]

            mock_query_ph_today = MagicMock()
            mock_ph_today = MagicMock()
            mock_ph_today.price = 10000.0
            mock_query_ph_today.filter_by.return_value.order_by.return_value.first.return_value = mock_ph_today

            mock_query_ph_prev = MagicMock()
            mock_ph_prev = MagicMock()
            mock_ph_prev.price = 0.0
            mock_query_ph_prev.filter.return_value.order_by.return_value.first.return_value = mock_ph_prev

            mock_query_score = MagicMock()
            mock_query_score.filter.return_value.order_by.return_value.first.return_value = None

            mock_query_bh_today = MagicMock()
            mock_bh_today = MagicMock()
            mock_bh_today.benefit = 0.5
            mock_query_bh_today.filter_by.return_value.order_by.return_value.first.return_value = mock_bh_today

            mock_query_bh_prev = MagicMock()
            mock_bh_prev = MagicMock()
            mock_bh_prev.benefit = 0.0
            mock_query_bh_prev.filter.return_value.order_by.return_value.first.return_value = mock_bh_prev

            db.query.side_effect = [
                mock_query_type,
                mock_query_products,
                mock_query_ph_today,
                mock_query_ph_prev,
                mock_query_score,
                mock_query_bh_today,
                mock_query_bh_prev,
            ]

            with patch("dashboard.pages.summary.get_last_score", return_value=5000.0):
                result = get_current_and_prev_avg("CPU")
                assert result is not None
                assert result["product_count"] == 1
                assert result["price_now"] == 10000.0
                assert result["score_now"] == 5000.0
                assert result["benefit_now"] == 0.5

    def test_returns_stats_with_prev_period(self):
        """Возвращает статистику с данными за предыдущий период."""
        with patch("dashboard.pages.summary.SessionLocal") as mock_session:
            db = MagicMock()
            mock_session.return_value = db

            mock_type = MagicMock()
            mock_type.id = 1

            mock_product = MagicMock()
            mock_product.id = 1
            mock_product.model_id = 1

            mock_query_type = MagicMock()
            mock_query_type.filter_by.return_value.first.return_value = mock_type
            mock_query_type.filter_by.return_value.all.return_value = [mock_product]

            mock_query_products = MagicMock()
            mock_query_products.filter_by.return_value.all.return_value = [mock_product]

            mock_query_ph_now = MagicMock()
            mock_ph_now = MagicMock()
            mock_ph_now.price = 10000.0
            mock_query_ph_now.filter_by.return_value.order_by.return_value.first.return_value = mock_ph_now

            mock_query_ph_prev = MagicMock()
            mock_ph_prev = MagicMock()
            mock_ph_prev.price = 12000.0
            mock_query_ph_prev.filter.return_value.order_by.return_value.first.return_value = mock_ph_prev

            mock_query_score = MagicMock()
            mock_query_score.filter.return_value.order_by.return_value.first.return_value = None

            mock_query_bh_now = MagicMock()
            mock_bh_now = MagicMock()
            mock_bh_now.benefit = 0.5
            mock_query_bh_now.filter_by.return_value.order_by.return_value.first.return_value = mock_bh_now

            mock_query_bh_prev = MagicMock()
            mock_bh_prev = MagicMock()
            mock_bh_prev.benefit = 0.4
            mock_query_bh_prev.filter.return_value.order_by.return_value.first.return_value = mock_bh_prev

            db.query.side_effect = [
                mock_query_type,
                mock_query_products,
                mock_query_ph_now,
                mock_query_ph_prev,
                mock_query_score,
                mock_query_bh_now,
                mock_query_bh_prev,
            ]

            with patch("dashboard.pages.summary.get_last_score", return_value=5000.0):
                result = get_current_and_prev_avg("CPU")
                assert result is not None
                assert result["price_now"] == 10000.0
                assert result["price_prev"] == 12000.0
