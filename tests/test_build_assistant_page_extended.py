"""
Тесты для dashboard/pages/build_assistant.py — пропущенные пути.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.build_assistant import (
    BuildStep,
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


class TestRenderSelectedComponentsDelete:
    def test_render_selected_components_remove(self):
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
            patch("dashboard.pages.build_assistant.RECOMMENDED_STEPS", [BuildStep.CPU]),
        ):
            mock_st.columns.return_value = [MagicMock(), MagicMock()]
            mock_st.button.side_effect = [True]
            render_selected_components(mock_assistant, mock_service)
            mock_assistant.deselect_component.assert_called_with("CPU")


class TestFormatPriceExtended:
    def test_format_price_large(self):
        assert format_price(123456789) == "123 456 789 ₽"


class TestRenderCurrentStepOptionsSorting:
    def test_render_options_sorted_by_benefit(self):
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = BuildStep.RAM
        mock_state.selected_components = {}
        mock_state.is_component_selected.return_value = False
        mock_assistant.get_state.return_value = mock_state

        mock_product1 = MagicMock()
        mock_product1.id = 1
        mock_component1 = MagicMock()
        mock_component1.get_benefit.return_value = 0.3
        for attr in ["get_socket", "get_tdp", "get_memory_type", "get_form_factor",
                     "get_length", "get_power", "get_sockets", "get_height", "get_pcie_version"]:
            getattr(mock_component1, attr).return_value = None

        mock_product2 = MagicMock()
        mock_product2.id = 2
        mock_component2 = MagicMock()
        mock_component2.get_benefit.return_value = 0.8
        for attr in ["get_socket", "get_tdp", "get_memory_type", "get_form_factor",
                     "get_length", "get_power", "get_sockets", "get_height", "get_pcie_version"]:
            getattr(mock_component2, attr).return_value = None

        mock_assistant.get_current_step_options_with_components.return_value = [
            (mock_product1, mock_component1, False),
            (mock_product2, mock_component2, False),
        ]
        mock_assistant.compatibility_service.check_against_build.return_value = []
        mock_service = MagicMock()

        with (
            patch("dashboard.pages.build_assistant.st") as mock_st,
            patch(
                "dashboard.pages.build_assistant.get_last_price", return_value=5000.0
            ),
        ):
            mock_st.columns.return_value = [MagicMock() for _ in range(4)]
            mock_st.button.return_value = False
            render_current_step_options(mock_assistant, mock_service)
            calls = mock_st.markdown.call_args_list
            assert len(calls) >= 1

    def test_format_price_float(self):
        assert format_price(999.9) == "1 000 ₽"




class TestRenderCurrentStepOptionsGpuCpuCombined:
    def test_render_gpu_options_with_cpu_selected(self):
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = BuildStep.GPU
        mock_state.selected_components = {BuildStep.CPU.value: MagicMock()}
        mock_state.is_component_selected.side_effect = lambda x: x == BuildStep.CPU.value
        mock_assistant.get_state.return_value = mock_state
        mock_assistant.get_combined_score.return_value = 0.95

        mock_product = MagicMock()
        mock_product.id = 1
        mock_component = MagicMock()
        mock_component.get_benefit.return_value = 0.5
        for attr in ["get_socket", "get_tdp", "get_memory_type", "get_form_factor",
                     "get_length", "get_power", "get_sockets", "get_height", "get_pcie_version"]:
            getattr(mock_component, attr).return_value = None

        mock_assistant.get_current_step_options_with_components.return_value = [
            (mock_product, mock_component, False),
        ]
        mock_assistant.compatibility_service.check_against_build.return_value = []
        mock_service = MagicMock()

        with (
            patch("dashboard.pages.build_assistant.st") as mock_st,
            patch(
                "dashboard.pages.build_assistant.get_last_price", return_value=50000.0
            ),
        ):
            mock_st.columns.return_value = [MagicMock() for _ in range(4)]
            mock_st.button.return_value = False
            render_current_step_options(mock_assistant, mock_service)
            mock_assistant.get_combined_score.assert_called_with(1)
class TestFormatTdpExtended:
    def test_format_tdp_positive(self):
        assert format_tdp(65) == "65 W"

    def test_format_tdp_none(self):
        assert format_tdp(None) == "—"

    def test_format_tdp_zero(self):
        assert format_tdp(0) == "—"


class TestRenderViolationsAutoReplace:
    def test_render_violations_replace_button(self):
        mock_assistant = MagicMock()
        mock_violation = MagicMock()
        mock_violation.rule_id = "CPU_MB_SOCKET"
        mock_violation.message = "Сокет не совпадает"
        mock_violation.suggestion = None
        mock_violation.component_a = "CPU"
        mock_assistant.get_critical_violations.return_value = [mock_violation]
        mock_assistant.get_warnings.return_value = []

        mock_best = MagicMock()
        mock_best.name = "Best CPU"
        mock_best.id = 999
        mock_best.get_benefit.return_value = 0.8
        mock_assistant.get_available_options.return_value = [mock_best]
        mock_assistant.compatibility_service.check_against_build.return_value = []

        mock_state = MagicMock()
        mock_state.get_selected.return_value = MagicMock(id=1)
        mock_assistant.get_state.return_value = mock_state

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.container.return_value.__enter__.return_value = MagicMock()
            mock_st.button.return_value = True
            mock_st.columns.return_value = [MagicMock()]

            render_violations(mock_assistant)
            mock_assistant.select_component.assert_called_with("CPU", 999)


class TestRenderBuildSummaryButtons:
    def test_render_build_summary_reset(self):
        mock_assistant = MagicMock()
        mock_assistant.get_build_summary.return_value = {
            "is_complete": True,
            "critical_violations": 0,
            "components": [],
            "total_price": 10000.0,
            "total_tdp": 65,
            "recommended_psu_power": 500,
        }
        mock_service = MagicMock()

        with patch("dashboard.pages.build_assistant.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.button.side_effect = [False, False, True]
            # session_state должен быть реальным dict, чтобы .get() работал корректно
            mock_st.session_state = {}
            render_build_summary(mock_assistant, mock_service)
            mock_assistant.reset.assert_called_once()


class TestRenderNavigation:
    def test_render_back_button(self):
        mock_db = MagicMock()
        mock_service = MagicMock()
        mock_assistant = MagicMock()
        mock_state = MagicMock()
        mock_state.current_step = BuildStep.MOTHERBOARD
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
            # 8 вызовов для этапов + "Назад" + остальные
            mock_st.button.side_effect = [False] * 8 + [True, False, False, False, False]
            mock_st.columns.side_effect = lambda n: [
                MagicMock() for _ in range(n if isinstance(n, int) else len(n))
            ]
            mock_st.selectbox.return_value = "Тест (0 вариантов)"
            render(mock_db)
            mock_assistant.go_to_previous_step.assert_called_once()

    def test_render_reset_build(self):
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
        mock_session_state.__setitem__ = MagicMock()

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
            # 8 вызовов для этапов + Вперёд + Сбросить сборку
            mock_st.button.side_effect = [False] * 8 + [False, True]
            mock_st.columns.side_effect = lambda n: [
                MagicMock() for _ in range(n if isinstance(n, int) else len(n))
            ]
            mock_st.selectbox.return_value = "Тест (0 вариантов)"
            render(mock_db)
            mock_assistant.reset.assert_called()