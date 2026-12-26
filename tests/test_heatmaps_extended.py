"""
Тесты для dashboard/pages/heatmaps.py — пропущенные пути.
Покрывают render(), get_*_components(), edge cases в compute функциях.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.heatmaps import (
    get_cpu_components,
    get_gpu_components,
    get_mb_components,
    render,
)


class TestGetCpuComponents:
    def test_returns_sorted_cpus_by_score(self):
        db = MagicMock()
        mock_cpu1 = MagicMock()
        mock_cpu1.name = "CPU Low"
        mock_cpu1.get_score.return_value = 5000.0
        mock_cpu2 = MagicMock()
        mock_cpu2.name = "CPU High"
        mock_cpu2.get_score.return_value = 15000.0
        mock_cpu3 = MagicMock()
        mock_cpu3.name = "CPU Mid"
        mock_cpu3.get_score.return_value = 10000.0

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_cpu_components.return_value = [
                mock_cpu1, mock_cpu2, mock_cpu3,
            ]
            result = get_cpu_components(db)
            assert result[0].name == "CPU High"
            assert result[1].name == "CPU Mid"
            assert result[2].name == "CPU Low"

    def test_returns_empty_list(self):
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_cpu_components.return_value = []
            result = get_cpu_components(db)
            assert result == []


class TestGetGpuComponents:
    def test_returns_sorted_gpus_by_score(self):
        db = MagicMock()
        mock_gpu1 = MagicMock()
        mock_gpu1.name = "GPU Low"
        mock_gpu1.get_score.return_value = 5000.0
        mock_gpu2 = MagicMock()
        mock_gpu2.name = "GPU High"
        mock_gpu2.get_score.return_value = 15000.0

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_gpu_components.return_value = [
                mock_gpu1, mock_gpu2,
            ]
            result = get_gpu_components(db)
            assert result[0].name == "GPU High"
            assert result[1].name == "GPU Low"

    def test_returns_empty_list(self):
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_gpu_components.return_value = []
            result = get_gpu_components(db)
            assert result == []


class TestGetMbComponents:
    def test_returns_mbs(self):
        db = MagicMock()
        mock_mb = MagicMock()
        mock_mb.name = "MB 1"

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_mb_components.return_value = [mock_mb]
            result = get_mb_components(db)
            assert result == [mock_mb]

    def test_returns_empty_list(self):
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_mb_components.return_value = []
            result = get_mb_components(db)
            assert result == []
            assert result == []


class TestRender:
    def test_render_with_no_data(self):
        db = MagicMock()

        with (
            patch("dashboard.pages.heatmaps.get_cpu_components", return_value=[]),
            patch("dashboard.pages.heatmaps.get_gpu_components", return_value=[]),
            patch("dashboard.pages.heatmaps.get_mb_components", return_value=[]),
            patch("dashboard.pages.heatmaps.compute_heatmap_benefit",
                  return_value=(None, None, None)),
            patch("dashboard.pages.heatmaps.compute_heatmap_optimal",
                  return_value=(None, None, None)),
            patch("dashboard.pages.heatmaps.compute_heatmap_combined",
                  return_value=(None, None, None)),
            patch("dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit",
                  return_value=(None, None, None)),
            patch("dashboard.pages.heatmaps.compute_heatmap_power",
                  return_value=(None, None, None)),
            patch("dashboard.pages.heatmaps.compute_heatmap_combined_cpu_mb",
                  return_value=(None, None, None)),
            patch("dashboard.pages.heatmaps.st") as mock_st,
        ):
            mock_tabs = [MagicMock() for _ in range(7)]
            mock_st.tabs.return_value = mock_tabs
            for tab in mock_tabs:
                tab.__enter__ = MagicMock(return_value=tab)
                tab.__exit__ = MagicMock(return_value=False)

            render(db)

            assert mock_st.warning.call_count >= 1

    def test_render_with_data(self):
        db = MagicMock()

        mock_cpu = MagicMock()
        mock_cpu.name = "CPU 1"
        mock_cpu.get_score.return_value = 10000.0
        mock_cpu.get_benefit.return_value = 0.5
        mock_cpu.get_socket.return_value = "LGA 1700"
        mock_cpu.get_pcie_version.return_value = 5.0
        mock_cpu.get_tdp.return_value = 65

        mock_gpu = MagicMock()
        mock_gpu.name = "GPU 1"
        mock_gpu.get_score.return_value = 20000.0
        mock_gpu.get_benefit.return_value = 0.8

        mock_mb = MagicMock()
        mock_mb.name = "MB 1"
        mock_mb.get_score.return_value = 8000.0
        mock_mb.get_benefit.return_value = 0.4
        mock_mb.get_socket.return_value = "LGA 1700"
        mock_mb.get_pcie_version.return_value = 5.0
        mock_mb.get_phase.return_value = 12

        with (
            patch("dashboard.pages.heatmaps.get_cpu_components", return_value=[mock_cpu]),
            patch("dashboard.pages.heatmaps.get_gpu_components", return_value=[mock_gpu]),
            patch("dashboard.pages.heatmaps.get_mb_components", return_value=[mock_mb]),
            patch("dashboard.pages.heatmaps.compute_heatmap_benefit",
                  return_value=(["CPU 1"], ["GPU 1"], [[0.4]])),
            patch("dashboard.pages.heatmaps.compute_heatmap_optimal",
                  return_value=(["CPU 1"], ["GPU 1"], [[0.5]])),
            patch("dashboard.pages.heatmaps.compute_heatmap_combined",
                  return_value=(["CPU 1"], ["GPU 1"], [[0.2]])),
            patch("dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit",
                  return_value=(["CPU 1"], ["MB 1"], [[0.2]])),
            patch("dashboard.pages.heatmaps.compute_heatmap_power",
                  return_value=(["CPU 1"], ["MB 1"], [[1.5]])),
            patch("dashboard.pages.heatmaps.compute_heatmap_combined_cpu_mb",
                  return_value=(["CPU 1"], ["MB 1"], [[0.3]])),
            patch("dashboard.pages.heatmaps.normalize_matrix",
                  return_value=[[0.5]]),
            patch("dashboard.pages.heatmaps.px") as mock_px,
            patch("dashboard.pages.heatmaps.st") as mock_st,
        ):
            mock_fig = MagicMock()
            mock_px.imshow.return_value = mock_fig
            mock_tabs = [MagicMock() for _ in range(7)]
            mock_st.tabs.return_value = mock_tabs
            for tab in mock_tabs:
                tab.__enter__ = MagicMock(return_value=tab)
                tab.__exit__ = MagicMock(return_value=False)

            render(db)

            assert mock_px.imshow.call_count >= 1
            assert mock_st.plotly_chart.call_count >= 1