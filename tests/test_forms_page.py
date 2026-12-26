"""
Тесты для dashboard/pages/forms.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.forms import edit_attributes


class TestEditAttributes:
    """Тесты для edit_attributes."""

    def test_shows_warning_when_type_not_found(self):
        """Показывает предупреждение когда тип не найден."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.first.return_value = None

        with patch("streamlit.warning") as mock_warning:
            edit_attributes(db, "NonExistent")
            mock_warning.assert_called_with("Тип NonExistent не найден в БД.")

    def test_shows_info_when_no_products(self):
        """Показывает информацию когда нет продуктов."""
        db = MagicMock()
        mock_type = MagicMock()
        mock_type.id = 1
        db.query.return_value.filter_by.return_value.first.return_value = mock_type
        db.query.return_value.filter_by.return_value.all.return_value = []

        with patch("streamlit.info") as mock_info:
            edit_attributes(db, "CPU")
            mock_info.assert_called_with("Нет продуктов типа CPU.")

    def test_edits_image_url(self):
        """Редактирует URL изображения."""
        db = MagicMock()
        mock_type = MagicMock()
        mock_type.id = 1
        db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.name = "Test CPU"
        mock_product.image_url = None
        mock_product.model_id = None
        db.query.return_value.filter_by.return_value.all.return_value = [mock_product]
        db.query.return_value.filter_by.return_value.first.return_value = mock_product

        mock_cols = [MagicMock(), MagicMock()]

        with (
            patch("streamlit.selectbox", return_value="Test CPU"),
            patch("dashboard.pages.forms.safe_image"),
            patch("streamlit.text_input", return_value="https://example.com/image.jpg"),
            patch("streamlit.button", return_value=True),
            patch("streamlit.error"),
            patch("streamlit.success") as mock_success,
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.metric"),
            patch("dashboard.pages.forms.get_last_price", return_value=None),
        ):
            edit_attributes(db, "CPU")
            assert mock_product.image_url == "https://example.com/image.jpg"
            mock_success.assert_called_with("URL изображения обновлён!")

    def test_rejects_invalid_image_url(self):
        """Отклоняет некорректный URL изображения."""
        db = MagicMock()
        mock_type = MagicMock()
        mock_type.id = 1
        db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.name = "Test CPU"
        mock_product.image_url = None
        mock_product.model_id = None
        db.query.return_value.filter_by.return_value.all.return_value = [mock_product]
        db.query.return_value.filter_by.return_value.first.return_value = mock_product

        mock_cols = [MagicMock(), MagicMock()]

        with (
            patch("streamlit.selectbox", return_value="Test CPU"),
            patch("dashboard.pages.forms.safe_image"),
            patch("streamlit.text_input", return_value="invalid-url"),
            patch("streamlit.button", return_value=True),
            patch("streamlit.error") as mock_error,
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.metric"),
            patch("dashboard.pages.forms.get_last_price", return_value=None),
        ):
            edit_attributes(db, "CPU")
            mock_error.assert_called_with(
                "URL изображения должен начинаться с http:// или https://"
            )

    def test_updates_price(self):
        """Обновляет цену продукта."""
        db = MagicMock()
        mock_type = MagicMock()
        mock_type.id = 1
        db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.name = "Test CPU"
        mock_product.image_url = None
        mock_product.model_id = None
        db.query.return_value.filter_by.return_value.all.return_value = [mock_product]
        db.query.return_value.filter_by.return_value.first.return_value = mock_product

        mock_cols = [MagicMock(), MagicMock()]

        with (
            patch("streamlit.selectbox", return_value="Test CPU"),
            patch("dashboard.pages.forms.safe_image"),
            patch("dashboard.pages.forms.get_last_price", return_value=None),
            patch("streamlit.metric"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.number_input", return_value=5000.0),
            patch("streamlit.checkbox", return_value=True),
            patch("streamlit.success") as mock_success,
        ):
            edit_attributes(db, "CPU")
            mock_success.assert_called()

    def test_price_same_as_current(self):
        """Когда новая цена совпадает с текущей, показывает info."""
        db = MagicMock()
        mock_type = MagicMock()
        mock_type.id = 1
        db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.name = "Test CPU"
        mock_product.image_url = None
        mock_product.model_id = None
        db.query.return_value.filter_by.return_value.all.return_value = [mock_product]
        db.query.return_value.filter_by.return_value.first.return_value = mock_product

        mock_cols = [MagicMock(), MagicMock()]

        with (
            patch("streamlit.selectbox", return_value="Test CPU"),
            patch("dashboard.pages.forms.safe_image"),
            patch("dashboard.pages.forms.get_last_price", return_value=5000.0),
            patch("streamlit.metric"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.number_input", return_value=5000.0),
            patch("streamlit.info") as mock_info,
        ):
            edit_attributes(db, "CPU")
            mock_info.assert_called_with(
                "Новая цена совпадает с текущей, изменений не требуется."
            )

    def test_updates_score(self):
        """Обновляет скор продукта."""
        db = MagicMock()
        mock_type = MagicMock()
        mock_type.id = 1
        db.query.return_value.filter_by.return_value.first.return_value = mock_type

        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.name = "Test CPU"
        mock_product.image_url = None
        mock_product.model_id = 10
        db.query.return_value.filter_by.return_value.all.return_value = [mock_product]
        db.query.return_value.filter_by.return_value.first.return_value = mock_product

        mock_cols = [MagicMock(), MagicMock()]

        with (
            patch("streamlit.selectbox", return_value="Test CPU"),
            patch("dashboard.pages.forms.safe_image"),
            patch("dashboard.pages.forms.get_last_price", return_value=None),
            patch("dashboard.pages.forms.get_last_score", return_value=None),
            patch("streamlit.metric"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.number_input", return_value=5000.0),
            patch("streamlit.checkbox", return_value=True),
            patch("streamlit.success") as mock_success,
            patch("dashboard.pages.forms.update_benefit_for_product"),
        ):
            edit_attributes(db, "CPU")
            mock_success.assert_called()

    def test_render_no_types(self):
        """render показывает info когда нет типов с продуктами."""
        db = MagicMock()
        db.query.return_value.all.return_value = []

        with patch("streamlit.info") as mock_info:
            from dashboard.pages.forms import render

            render(db)
            mock_info.assert_called_with("Нет данных о типах продуктов в БД.")
