"""
Тесты для dnsight/workers/recalc.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.workers.recalc import recalculate_scores


class TestRecalculateScores:
    """Тесты для recalculate_scores."""

    def setup_method(self):
        self.db = MagicMock()
        self.db.query.return_value.filter_by.return_value.first.return_value = None

    def test_recalculate_scores_empty_types(self):
        """Пересчёт с пустым списком типов не вызывает ошибок."""
        self.db.query.return_value.filter_by.return_value.first.return_value = None
        recalculate_scores(db=self.db)

    def test_recalculate_scores_with_models(self):
        """Пересчёт с моделями компонентов."""
        mock_type = MagicMock()
        mock_type.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_model = MagicMock()
        mock_model.id = 1
        self.db.query.return_value.filter_by.return_value.all.return_value = [
            mock_model
        ]

        mock_product = MagicMock()
        mock_product.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = (
            mock_product
        )

        mock_attr = MagicMock()
        mock_attr.attribute.name = "Тестовый атрибут"
        mock_attr.raw_value = "тестовое значение"
        self.db.query.return_value.filter_by.return_value.all.return_value = [mock_attr]

        with (
            patch(
                "dnsight.workers.recalc.calculate_motherboard_score", return_value=85.0
            ),
            patch("dnsight.workers.recalc.update_benefit_for_product"),
        ):
            recalculate_scores(db=self.db)

    def test_recalculate_scores_type_not_found(self):
        """Пересчёт когда тип продукта не найден."""
        self.db.query.return_value.filter_by.return_value.first.return_value = None
        recalculate_scores(db=self.db)

    def test_recalculate_scores_no_models(self):
        """Пересчёт когда нет моделей для типа."""
        mock_type = MagicMock()
        mock_type.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = mock_type
        self.db.query.return_value.filter_by.return_value.all.return_value = []
        recalculate_scores(db=self.db)

    def test_recalculate_scores_product_not_found(self):
        """Пересчёт когда продукт не найден для модели."""
        mock_type = MagicMock()
        mock_type.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_model = MagicMock()
        mock_model.id = 1
        self.db.query.return_value.filter_by.return_value.all.return_value = [
            mock_model
        ]

        self.db.query.return_value.filter_by.return_value.first.return_value = None
        recalculate_scores(db=self.db)

    def test_recalculate_scores_score_none(self):
        """Пересчёт когда calculate_score возвращает None."""
        mock_type = MagicMock()
        mock_type.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_model = MagicMock()
        mock_model.id = 1
        self.db.query.return_value.filter_by.return_value.all.return_value = [
            mock_model
        ]

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.name = "Test Product"
        mock_product.url = "https://example.com/product"
        self.db.query.return_value.filter_by.return_value.first.return_value = (
            mock_product
        )

        mock_attr = MagicMock()
        mock_attr.attribute.name = "Тест"
        mock_attr.raw_value = "значение"
        self.db.query.return_value.filter_by.return_value.all.return_value = [mock_attr]

        with (
            patch(
                "dnsight.workers.recalc.calculate_motherboard_score", return_value=None
            ),
            patch("dnsight.workers.recalc.update_benefit_for_product"),
        ):
            recalculate_scores(db=self.db)

    def test_with_status_object(self):
        """Работа со status объектом Streamlit."""
        mock_type = MagicMock()
        mock_type.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_model = MagicMock()
        mock_model.id = 1
        self.db.query.return_value.filter_by.return_value.all.return_value = [
            mock_model
        ]

        mock_product = MagicMock()
        mock_product.id = 1
        self.db.query.return_value.filter_by.return_value.first.return_value = (
            mock_product
        )

        mock_attr = MagicMock()
        mock_attr.attribute.name = "Тест"
        mock_attr.raw_value = "значение"
        self.db.query.return_value.filter_by.return_value.all.return_value = [mock_attr]

        mock_status = MagicMock()
        with (
            patch(
                "dnsight.workers.recalc.calculate_motherboard_score", return_value=85.0
            ),
            patch("dnsight.workers.recalc.update_benefit_for_product"),
        ):
            recalculate_scores(db=self.db, status=mock_status)
        mock_status.update.assert_called()
