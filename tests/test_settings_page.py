"""
Тесты для dashboard/pages/settings.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestSettingsPage:
    """Тесты для страницы настроек."""

    def _setup_mocks(self):
        """Настройка общих моков для тестов."""
        patches = [
            patch(
                "dashboard.pages.settings.DNS_CATEGORIES",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.CATEGORY_TO_TYPE",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.PASSMARK_CATEGORY_TO_TYPE",
                {"cpu": "cpu", "gpu": "gpu"},
            ),
            patch(
                "dashboard.pages.settings.get_setting_json", return_value=["CPU", "GPU"]
            ),
            patch("dashboard.pages.settings.set_setting_json"),
            patch("dashboard.pages.settings.safe_create_backup", return_value=True),
        ]

        for p in patches:
            p.start()

    def _stop_mocks(self):
        """Остановка всех патчей."""
        patch.stopall()

    def _mock_streamlit(self):
        """Настройка моков для всех вызовов Streamlit."""
        mock_cols = [MagicMock(), MagicMock()]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.button", return_value=False),
            patch("streamlit.multiselect", return_value=["CPU", "GPU"]),
            patch("streamlit.info"),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.caption"),
            patch("streamlit.divider"),
        ]

        for p in patches:
            p.start()

        return mock_cols

    def test_render_with_default_settings(self):
        """Рендеринг страницы настроек с настройками по умолчанию."""
        self._setup_mocks()
        self._mock_streamlit()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            self._stop_mocks()

    def test_render_dns_categories(self):
        """Рендеринг категории DNS."""
        self._setup_mocks()
        self._mock_streamlit()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            self._stop_mocks()

    def test_render_passmark_categories(self):
        """Рендеринг категории PassMark."""
        self._setup_mocks()
        self._mock_streamlit()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            self._stop_mocks()

    def test_render_backup_section(self):
        """Рендеринг секции бэкапа."""
        self._setup_mocks()
        self._mock_streamlit()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            self._stop_mocks()

    def test_dns_select_all_button(self):
        """Кнопка 'Все' для DNS категорий."""
        self._setup_mocks()
        mock_cols = [MagicMock(), MagicMock()]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.button", return_value=True),
            patch("streamlit.multiselect", return_value=["CPU", "GPU", "Motherboard"]),
            patch("streamlit.info"),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.caption"),
            patch("streamlit.divider"),
            patch(
                "dashboard.pages.settings.DNS_CATEGORIES",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.CATEGORY_TO_TYPE",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.PASSMARK_CATEGORY_TO_TYPE",
                {"cpu": "cpu", "gpu": "gpu"},
            ),
            patch(
                "dashboard.pages.settings.get_setting_json",
                return_value=["CPU", "GPU", "Motherboard"],
            ),
            patch("dashboard.pages.settings.set_setting_json"),
            patch("dashboard.pages.settings.safe_create_backup", return_value=True),
        ]

        for p in patches:
            p.start()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            patch.stopall()

    def test_dns_select_none_button(self):
        """Кнопка 'Ни одной' для DNS категорий."""
        self._setup_mocks()
        mock_cols = [MagicMock(), MagicMock()]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.button", return_value=True),
            patch("streamlit.multiselect", return_value=[]),
            patch("streamlit.info"),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.caption"),
            patch("streamlit.divider"),
            patch(
                "dashboard.pages.settings.DNS_CATEGORIES",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.CATEGORY_TO_TYPE",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.PASSMARK_CATEGORY_TO_TYPE",
                {"cpu": "cpu", "gpu": "gpu"},
            ),
            patch("dashboard.pages.settings.get_setting_json", return_value=[]),
            patch("dashboard.pages.settings.set_setting_json"),
            patch("dashboard.pages.settings.safe_create_backup", return_value=True),
        ]

        for p in patches:
            p.start()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            patch.stopall()

    def test_passmark_select_all_button(self):
        """Кнопка 'Все' для PassMark категорий."""
        self._setup_mocks()
        mock_cols = [MagicMock(), MagicMock()]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.button", return_value=True),
            patch("streamlit.multiselect", return_value=["cpu", "gpu"]),
            patch("streamlit.info"),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.caption"),
            patch("streamlit.divider"),
            patch(
                "dashboard.pages.settings.DNS_CATEGORIES",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.CATEGORY_TO_TYPE",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.PASSMARK_CATEGORY_TO_TYPE",
                {"cpu": "cpu", "gpu": "gpu"},
            ),
            patch(
                "dashboard.pages.settings.get_setting_json", return_value=["cpu", "gpu"]
            ),
            patch("dashboard.pages.settings.set_setting_json"),
            patch("dashboard.pages.settings.safe_create_backup", return_value=True),
        ]

        for p in patches:
            p.start()

        try:
            from dashboard.pages.settings import render

            db = MagicMock()
            render(db)
        finally:
            patch.stopall()

    def test_backup_button_click(self):
        """Клик по кнопке создания бэкапа."""
        self._setup_mocks()
        mock_cols = [MagicMock(), MagicMock()]

        patches = [
            patch("streamlit.markdown"),
            patch("streamlit.subheader"),
            patch("streamlit.columns", return_value=mock_cols),
            patch("streamlit.button", return_value=True),
            patch("streamlit.multiselect", return_value=["CPU", "GPU"]),
            patch("streamlit.info"),
            patch("streamlit.warning"),
            patch("streamlit.error"),
            patch("streamlit.success"),
            patch("streamlit.caption"),
            patch("streamlit.divider"),
            patch(
                "dashboard.pages.settings.DNS_CATEGORIES",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.CATEGORY_TO_TYPE",
                {"CPU": "CPU", "GPU": "GPU", "Motherboard": "Motherboard"},
            ),
            patch(
                "dashboard.pages.settings.PASSMARK_CATEGORY_TO_TYPE",
                {"cpu": "cpu", "gpu": "gpu"},
            ),
            patch(
                "dashboard.pages.settings.get_setting_json", return_value=["CPU", "GPU"]
            ),
            patch("dashboard.pages.settings.set_setting_json"),
            patch("dashboard.pages.settings.safe_create_backup", return_value=True),
        ]

        for p in patches:
            p.start()

        try:
            from unittest.mock import patch as _patch

            from dashboard.pages.settings import render

            _mock_backup = _patch(
                "dashboard.pages.settings.safe_create_backup", return_value=True
            ).start()
            db = MagicMock()
            render(db)
            _mock_backup.assert_called_once()
        finally:
            patch.stopall()
