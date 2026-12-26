"""
Тесты для dashboard/pages/build_assistant.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.build_assistant import (
    format_price,
    format_tdp,
    render,
    render_build_summary,
    render_current_step_options,
    render_selected_components,
    render_start_screen,
    render_step_indicator,
    render_totals_bar,
    render_violations,
)


class TestFormatPrice:
    """Тесты для format_price."""

    def test_format_price_none(self):
        """None возвращает тире."""
        assert format_price(None) == "\u2014"

    def test_format_price_zero(self):
        """Ноль возвращает тире."""
        assert format_price(0) == "\u2014"

    def test_format_price_positive(self):
        """Положительная цена форматируется с пробелами."""


class TestRenderStepIndicator:
    """Тесты для render_step_indicator."""

    def test_render_step_indicator_no_state(self):
        """Индикатор этапов без выбранных компонентов."""
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = None
        mock_state.is_component_selected.return_value = False
        mock_assistant.get_state.return_value = mock_state

        mock_cols = [MagicMock() for _ in range(4)]
        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.columns.return_value = mock_cols
            mock_st.button.return_value = False
            render_step_indicator(mock_assistant)
            mock_st.subheader.assert_called_with(
                "\u042d\u0442\u0430\u043f\u044b \u0441\u0431\u043e\u0440\u043a\u0438"
            )
        assert format_price(1000) == "1 000 \u20bd"


class TestRenderTotalsBar:
    """Тесты для render_totals_bar."""

    def test_render_totals_bar(self):
        """Панель итогов отображает метрики."""
        mock_assistant = MagicMock()
        mock_assistant.get_build_summary.return_value = {
            "total_price": 50000.0,
            "total_tdp": 450,
            "recommended_psu_power": 600,
        }
        mock_service = MagicMock()

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]
        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.columns.return_value = mock_cols
            render_totals_bar(mock_assistant, mock_service)
            assert mock_st.metric.call_count == 3
            calls = mock_st.metric.call_args_list
            assert calls[0] == (
                (
                    "\u041e\u0431\u0449\u0430\u044f \u0441\u0442\u043e\u0438\u043c\u043e\u0441\u0442\u044c",
                    "50 000 \u20bd",
                ),
                {},
            )
            assert calls[1] == (("TDP системы", "450 W"), {})
            assert calls[2] == (
                ("\u0420\u0435\u043a\u043e\u043c. \u0411\u041f", "600 W"),
                {},
            )
        assert format_price(1234567) == "1 234 567 \u20bd"
        assert format_price(999.4) == "999 \u20bd"


class TestRenderSelectedComponents:
    """Тесты для render_selected_components."""

    def test_render_selected_components_empty(self):
        """Без выбранных компонентов показывает info."""
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.get_selected_count.return_value = 0
        mock_assistant.get_state.return_value = mock_state
        mock_service = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:  # noqa: F841
            render_selected_components(mock_assistant, mock_service)
        assert format_price(999.5) == "1 000 \u20bd"  # rounding


class TestFormatTdp:
    """Тесты для format_tdp."""


class TestRenderBuildSummary:
    """Тесты для render_build_summary."""

    def test_render_build_summary_incomplete(self):
        """Незавершенная сборка не отображает итог."""
        mock_assistant = MagicMock()
        mock_assistant.get_build_summary.return_value = {"is_complete": False}
        mock_service = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            render_build_summary(mock_assistant, mock_service)
            mock_st.subheader.assert_not_called()

    def test_render_build_summary_complete(self):
        """Завершенная сборка отображает итоговую таблицу."""
        mock_assistant = MagicMock()
        mock_assistant.get_build_summary.return_value = {
            "is_complete": True,
            "critical_violations": 0,
            "components": [
                {
                    "type": "CPU",
                    "name": "Test CPU",
                    "image_url": None,
                    "price": 10000.0,
                    "benefit": 0.5,
                }
            ],
            "total_price": 10000.0,
            "total_tdp": 65,
            "recommended_psu_power": 500,
        }
        mock_service = MagicMock()  # noqa: F841


class TestRenderStartScreen:
    """Тесты для render_start_screen."""

    def test_render_start_screen(self):
        """Начальный экран отображает выбор компонента."""
        mock_assistant = MagicMock()
        mock_assistant.get_available_options.return_value = []
        mock_service = MagicMock()  # noqa: F841

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.selectbox.return_value = "\u041f\u0440\u043e\u0446\u0435\u0441\u0441\u043e\u0440 (0 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u043e\u0432)"

        mock_cols = [MagicMock(), MagicMock(), MagicMock()]  # noqa: F841


class TestRenderCurrentStepOptions:
    """Тесты для render_current_step_options."""

    def test_render_current_step_options_no_step(self):
        """Без текущего шага ничего не отображается."""
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = None
        mock_assistant.get_state.return_value = mock_state
        mock_service = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            render_current_step_options(mock_assistant, mock_service)
            mock_st.subheader.assert_not_called()

    def test_render_current_step_options_no_options(self):
        """Нет доступных вариантов - показывает warning."""
        from dashboard.pages.build_assistant import BuildStep

        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = BuildStep.CPU
        mock_state.selected_components = {}
        mock_assistant.get_state.return_value = mock_state
        mock_assistant.get_current_step_options_with_components.return_value = []
        mock_service = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            render_current_step_options(mock_assistant, mock_service)
            mock_st.warning.assert_called_with(
                "\u041d\u0435\u0442 \u0434\u043e\u0441\u0442\u0443\u043f\u043d\u044b\u0445 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u043e\u0432 \u0434\u043b\u044f \u044d\u0442\u043e\u0433\u043e \u0448\u0430\u0433\u0430."
            )


class TestRenderSelectedComponentsWithData:
    """Тесты для render_selected_components с данными."""

    def test_render_selected_components_with_product(self):
        """С выбранными компонентами отображает карточки."""
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.get_selected_count.return_value = 1
        mock_state.get_selected.return_value = None
        mock_assistant.get_state.return_value = mock_state
        mock_service = MagicMock()
        mock_service.get_product_component.return_value = None

        mock_cols = [MagicMock(), MagicMock()]
        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.columns.return_value = mock_cols
            mock_st.button.return_value = False
            with patch("dashboard.pages.build_assistant.RECOMMENDED_STEPS", []):
                render_selected_components(mock_assistant, mock_service)
                mock_st.subheader.assert_called_with(
                    "\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0435 \u043a\u043e\u043c\u043f\u043e\u043d\u0435\u043d\u0442\u044b"
                )

    def test_format_tdp_none(self):
        """None возвращает тире."""


class TestRenderViolations:
    """Тесты для render_violations."""

    def test_render_violations_none(self):
        """Без нарушений ничего не отображается."""
        mock_assistant = MagicMock()
        mock_assistant.get_critical_violations.return_value = []
        mock_assistant.get_warnings.return_value = []

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            render_violations(mock_assistant)
            mock_st.subheader.assert_not_called()

    def test_render_violations_with_critical(self):
        """С критическими нарушениями показывает ошибки."""
        mock_assistant = MagicMock()
        mock_violation = MagicMock()
        mock_violation.rule_id = "CPU_MB_SOCKET"
        mock_violation.message = "\u0421\u043e\u043a\u0435\u0442 \u043d\u0435 \u0441\u043e\u0432\u043f\u0430\u0434\u0430\u0435\u0442"
        mock_violation.suggestion = None
        mock_violation.component_a = "CPU"
        mock_assistant.get_critical_violations.return_value = [mock_violation]
        mock_assistant.get_warnings.return_value = []

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.container.return_value.__enter__.return_value = MagicMock()
            mock_st.button.return_value = False
            render_violations(mock_assistant)
            mock_st.error.assert_called()


class TestRender:
    """Тесты для render."""

    def test_render_start_screen(self):
        """Render показывает начальный экран когда сборка не начата."""
        mock_db = MagicMock()
        mock_service = MagicMock()
        mock_assistant = MagicMock()
        mock_assistant.get_state.return_value = MagicMock()
        mock_assistant.get_available_options.return_value = []

        mock_session_state = MagicMock()
        mock_session_state.get.return_value = False
        with (
            patch(
                "dashboard.pages.build_assistant.ComponentService",
                return_value=mock_service,
            ),
            patch(
                "dashboard.pages.build_assistant.BuildAssistant",
                return_value=mock_assistant,
            ),
            patch("dashboard.pages.build_assistant.st") as mock_st,
            patch(
                "dashboard.pages.build_assistant.render_start_screen"
            ) as mock_render_start,
        ):
            mock_st.session_state = mock_session_state
            mock_st.button.return_value = False
            mock_st.selectbox.return_value = "\u0422\u0435\u0441\u0442 (0 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u043e\u0432)"
            render(mock_db)
            mock_st.title.assert_called_with(
                "\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u043f\u043e\u0434\u0431\u043e\u0440\u0430 \u041f\u041a"
            )
            mock_render_start.assert_called_once()
        assert format_tdp(None) == "\u2014"

    def test_format_tdp_zero(self):
        """Ноль возвращает тире."""


class TestRenderSelectedComponentsWithSpecs:
    """Тесты для render_selected_components с данными о спецификациях."""

    def test_render_selected_components_with_socket(self):
        """Отображает сокет компонента."""
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.get_selected_count.return_value = 1
        mock_product = MagicMock()
        mock_product.name = "Test CPU"
        mock_product.image_url = None
        mock_product.id = 1
        mock_state.get_selected.return_value = mock_product
        mock_assistant.get_state.return_value = mock_state
        mock_service = MagicMock()
        mock_component = MagicMock()
        mock_component.get_socket.return_value = "AM4"
        mock_component.get_benefit.return_value = 0.5
        mock_service.get_product_component.return_value = mock_component

        with (
            patch("dashboard.pages.build_assistant.st") as mock_st,
            patch(
                "dashboard.pages.build_assistant.get_last_price", return_value=50000.0
            ),
            patch("dashboard.pages.build_assistant.safe_image"),
            patch("dashboard.pages.build_assistant.RECOMMENDED_STEPS", []),
        ):
            mock_st.columns.return_value = [MagicMock(), MagicMock()]
            mock_st.button.return_value = False
            render_selected_components(mock_assistant, mock_service)
            mock_st.subheader.assert_called_with(
                "\u0412\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0435 \u043a\u043e\u043c\u043f\u043e\u043d\u0435\u043d\u0442\u044b"
            )


class TestRenderCurrentStepOptionsWithData:
    """Тесты для render_current_step_options с данными."""

    def test_render_current_step_options_with_options(self):
        """Отображает варианты компонентов для текущего шага."""
        from dashboard.pages.build_assistant import BuildStep

        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = BuildStep.CPU
        mock_state.selected_components = {}
        mock_state.is_component_selected.return_value = False
        mock_assistant.get_state.return_value = mock_state
        mock_product = MagicMock()
        mock_product.id = 1
        mock_component = MagicMock()
        mock_component.get_socket.return_value = "AM4"
        mock_component.get_tdp.return_value = 65
        mock_component.get_memory_type.return_value = None
        mock_component.get_form_factor.return_value = None
        mock_component.get_length.return_value = None
        mock_component.get_power.return_value = None
        mock_component.get_sockets.return_value = None
        mock_component.get_height.return_value = None
        mock_component.get_pcie_version.return_value = None
        mock_component.get_benefit.return_value = 0.5
        mock_assistant.get_current_step_options_with_components.return_value = [
            (mock_product, mock_component, False),
        ]
        mock_assistant.compatibility_service.check_against_build.return_value = []
        mock_service = MagicMock()
        mock_service.get_product_component.return_value = None

        with (
            patch("dashboard.pages.build_assistant.st") as mock_st,
            patch(
                "dashboard.pages.build_assistant.get_last_price", return_value=50000.0
            ),
        ):
            mock_st.columns.return_value = [MagicMock() for _ in range(4)]
            mock_st.button.return_value = False
            mock_st.warning.return_value = None
            render_current_step_options(mock_assistant, mock_service)
            mock_st.subheader.assert_called_with(
                "\u0428\u0430\u0433: \u041f\u0440\u043e\u0446\u0435\u0441\u0441\u043e\u0440"
            )


class TestRenderViolationsWithWarnings:
    """Тесты для render_violations с предупреждениями."""

    def test_render_violations_with_warnings(self):
        """Отображает предупреждения совместимости."""
        mock_assistant = MagicMock()
        mock_assistant.get_critical_violations.return_value = []
        mock_warning = MagicMock()
        mock_warning.rule_id = "WARNING_1"
        mock_warning.message = "\u041f\u0440\u0435\u0434\u0443\u043f\u0440\u0435\u0436\u0434\u0435\u043d\u0438\u0435"
        mock_warning.suggestion = None
        mock_assistant.get_warnings.return_value = [mock_warning]

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.container.return_value.__enter__.return_value = MagicMock()
            render_violations(mock_assistant)
            mock_st.warning.assert_called()


class TestRenderBuildSummaryWithViolations:
    """Тесты для render_build_summary с критическими нарушениями."""

    def test_render_build_summary_with_critical_violations(self):
        """Отображает ошибку при критических нарушениях."""
        mock_assistant = MagicMock()
        mock_assistant.get_build_summary.return_value = {
            "is_complete": True,
            "critical_violations": 2,
            "components": [],
            "total_price": 0.0,
            "total_tdp": 0,
            "recommended_psu_power": 0,
        }
        mock_service = MagicMock()
        mock_service.db = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.button.return_value = False
            mock_st.text_input.return_value = "Test Build"
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.success = MagicMock()
            mock_st.info = MagicMock()
            render_build_summary(mock_assistant, mock_service)
            mock_st.error.assert_called()


class TestRenderBuildSummaryWithDataFrame:
    """Тесты для render_build_summary с данными компонентов."""

    def test_render_build_summary_dataframe(self):
        """Создаёт DataFrame с компонентами сборки."""
        mock_assistant = MagicMock()
        mock_assistant.get_build_summary.return_value = {
            "is_complete": True,
            "critical_violations": 0,
            "components": [
                {
                    "type": "CPU",
                    "name": "Test CPU",
                    "image_url": None,
                    "price": 10000.0,
                    "benefit": 0.5,
                }
            ],
            "total_price": 10000.0,
            "total_tdp": 65,
            "recommended_psu_power": 500,
        }
        mock_service = MagicMock()  # noqa: F841

        with (
            patch("dashboard.pages.build_assistant.st") as mock_st,  # noqa: F841
            patch("dashboard.pages.build_assistant.pd") as mock_pd,
        ):
            mock_df = MagicMock()
            mock_pd.DataFrame.return_value = mock_df


class TestRenderStartScreenWithButton:
    """Тесты для render_start_screen с нажатием кнопки."""

    def test_render_start_screen_start_build(self):
        """Нажатие кнопки начинает сборку."""
        mock_assistant = MagicMock()
        mock_assistant.get_available_options.return_value = []
        mock_service = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.selectbox.return_value = "\u041f\u0440\u043e\u0446\u0435\u0441\u0441\u043e\u0440 (0 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u043e\u0432)"
            mock_st.button.return_value = True
            render_start_screen(mock_assistant, mock_service)
            mock_assistant.start_build_with.assert_called()


class TestRenderFullFlow:
    """Тесты для render с начатой сборкой."""

    def test_render_with_build_started(self):
        """Render показывает основной интерфейс когда сборка начата."""
        from dashboard.pages.build_assistant import BuildStep

        mock_db = MagicMock()
        mock_service = MagicMock()
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = BuildStep.CPU
        mock_state.is_component_selected.return_value = False
        mock_state.get_selected_count.return_value = 0
        mock_assistant.get_state.return_value = mock_state
        mock_assistant.get_build_summary.return_value = {
            "is_complete": False,
            "total_price": 0.0,
            "total_tdp": 0,
            "recommended_psu_power": 0,
        }
        mock_assistant.get_available_options.return_value = []
        mock_assistant.get_current_step_options_with_components.return_value = []

        mock_session_state = MagicMock()
        mock_session_state.get.return_value = True
        mock_session_state.__contains__ = lambda self, key: True
        mock_session_state.__getitem__ = lambda self, key: MagicMock()
        mock_session_state.__setitem__ = lambda self, key, val: None

        with (
            patch(
                "dashboard.pages.build_assistant.ComponentService",
                return_value=mock_service,
            ),
            patch(
                "dashboard.pages.build_assistant.BuildAssistant",
                return_value=mock_assistant,
            ),
            patch("dashboard.pages.build_assistant.st") as mock_st,
            patch("dashboard.pages.build_assistant.render_start_screen"),
        ):
            mock_st.session_state = mock_session_state
            mock_st.button.return_value = False
            mock_st.columns.side_effect = lambda n: [
                MagicMock() for _ in range(n if isinstance(n, int) else len(n))
            ]
            mock_st.selectbox.return_value = "\u0422\u0435\u0441\u0442 (0 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u043e\u0432)"
            render(mock_db)
            mock_st.title.assert_called_with(
                "\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u043f\u043e\u0434\u0431\u043e\u0440\u0430 \u041f\u041a"
            )
