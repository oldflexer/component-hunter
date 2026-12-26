"""
Тесты для dnsight/workers/update_passmark.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.workers.update_passmark import (
    get_gpu_attribute_id,
    get_unique_gpu_raw_values,
    get_model_ids_for_raw_value,
    update_model_scores_and_benefit,
)


class TestGetGpuAttributeId:
    """Тесты для get_gpu_attribute_id."""

    def test_returns_attribute_id_when_found(self):
        """Возвращает ID атрибута когда он найден."""
        db = MagicMock()
        mock_attr = MagicMock()
        mock_attr.id = 5
        db.query.return_value.filter_by.return_value.first.return_value = mock_attr

        result = get_gpu_attribute_id(db)
        assert result == 5

    def test_raises_value_error_when_not_found(self):
        """Выбрасывает ValueError когда атрибут не найден."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.first.return_value = None

        try:
            get_gpu_attribute_id(db)
            assert False, "Должно быть ValueError"
        except ValueError as e:
            assert "Атрибут" in str(e)


class TestGetUniqueGpuRawValues:
    """Тесты для get_unique_gpu_raw_values."""

    def test_returns_list_of_raw_values(self):
        """Возвращает список уникальных значений атрибута."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.distinct.return_value.all.return_value = [
            ("NVIDIA RTX 3060",),
            ("AMD Radeon RX 6600",),
            ("Intel Arc A750",),
        ]

        result = get_unique_gpu_raw_values(db, 1)
        assert result == ["NVIDIA RTX 3060", "AMD Radeon RX 6600", "Intel Arc A750"]

    def test_filters_empty_values(self):
        """Фильтрует пустые значения."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.distinct.return_value.all.return_value = [
            ("NVIDIA RTX 3060",),
            (None,),
            ("",),
            ("AMD Radeon RX 6600",),
        ]

        result = get_unique_gpu_raw_values(db, 1)
        assert result == ["NVIDIA RTX 3060", "AMD Radeon RX 6600"]


class TestGetModelIdsForRawValue:
    """Тесты для get_model_ids_for_raw_value."""

    def test_returns_empty_when_no_product_ids(self):
        """Возвращает пустой список когда нет продуктов."""
        db = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value.distinct.return_value.all.return_value = []
        db.query.return_value = mock_query

        result = get_model_ids_for_raw_value(db, 1, "NonExistent")
        assert result == []

    def test_returns_empty_when_no_models(self):
        """Возвращает пустой список когда нет моделей."""
        db = MagicMock()
        mock_query1 = MagicMock()
        mock_query1.filter.return_value.distinct.return_value.all.return_value = [(1,), (2,)]
        mock_query2 = MagicMock()
        mock_query2.filter.return_value.filter.return_value.distinct.return_value.all.return_value = []
        db.query.side_effect = [mock_query1, mock_query2]

        result = get_model_ids_for_raw_value(db, 1, "NVIDIA RTX 3060")
        assert result == []


class TestUpdateModelScoresAndBenefit:
    """Тесты для update_model_scores_and_benefit."""

    def test_updates_scores_for_all_models(self):
        """Обновляет скоры для всех переданных моделей."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.all.return_value = []

        with patch("dnsight.workers.update_passmark.update_benefit_for_product"):
            update_model_scores_and_benefit(db, [1, 2, 3], 85.0)

            # Проверяем что ModelScore был создан для каждой модели
            assert db.add.call_count >= 3
            assert db.flush.call_count >= 3

    def test_updates_benefit_for_all_products(self):
        """Обновляет benefit для всех продуктов каждой модели."""
        db = MagicMock()
        mock_product = MagicMock()
        mock_product.id = 1
        db.query.return_value.filter_by.return_value.all.return_value = [mock_product]

        with patch("dnsight.workers.update_passmark.update_benefit_for_product") as mock_update_benefit:
            update_model_scores_and_benefit(db, [1], 85.0)
            mock_update_benefit.assert_called_once_with(mock_product, db)

    def test_logs_score_update(self):
        """Логирует обновление скора."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.all.return_value = []

        with patch("dnsight.workers.update_passmark.logger") as mock_logger:
            with patch("dnsight.workers.update_passmark.update_benefit_for_product"):
                update_model_scores_and_benefit(db, [1], 85.0)
                mock_logger.info.assert_called()