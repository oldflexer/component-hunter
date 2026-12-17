"""
Тесты для dashboard/pages/heatmaps.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.heatmaps import (
    get_cpu_socket_pcie,
    get_mb_socket_pcie,
    compute_heatmap_benefit,
    compute_heatmap_optimal,
    compute_heatmap_combined,
    compute_heatmap_cpu_mb_benefit,
    compute_heatmap_power,
    compute_heatmap_combined_cpu_mb,
)


class TestGetCpuSocketPcie:
    """Тесты для get_cpu_socket_pcie."""

    def test_returns_empty_list_when_no_cpus(self):
        """Возвращает пустой список когда нет CPU."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_cpu_components.return_value = []
            result = get_cpu_socket_pcie(db)
            assert result == []

    def test_returns_cpu_list_with_socket(self):
        """Возвращает список CPU с сокетом."""
        db = MagicMock()
        mock_cpu = MagicMock()
        mock_cpu.name = "Intel Core i5"
        mock_cpu.get_score.return_value = 10000.0
        mock_cpu.get_benefit.return_value = 0.5
        mock_cpu.get_socket.return_value = "LGA 1700"
        mock_cpu.get_pcie_version.return_value = 5.0
        mock_cpu.get_tdp.return_value = 65

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_cpu_components.return_value = [mock_cpu]
            result = get_cpu_socket_pcie(db)
            assert len(result) == 1
            assert result[0]["name"] == "Intel Core i5"
            assert result[0]["socket"] == "LGA 1700"

    def test_skips_cpu_without_socket(self):
        """Пропускает CPU без сокета."""
        db = MagicMock()
        mock_cpu = MagicMock()
        mock_cpu.name = "CPU No Socket"
        mock_cpu.get_score.return_value = 10000.0
        mock_cpu.get_benefit.return_value = 0.5
        mock_cpu.get_socket.return_value = None

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_cpu_components.return_value = [mock_cpu]
            result = get_cpu_socket_pcie(db)
            assert result == []


class TestGetMbSocketPcie:
    """Тесты для get_mb_socket_pcie."""

    def test_returns_empty_list_when_no_mbs(self):
        """Возвращает пустой список когда нет материнских плат."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_mb_components.return_value = []
            result = get_mb_socket_pcie(db)
            assert result == []

    def test_returns_mb_list_with_socket(self):
        """Возвращает список материнских плат с сокетом."""
        db = MagicMock()
        mock_mb = MagicMock()
        mock_mb.name = "ASUS ROG Strix"
        mock_mb.get_score.return_value = 8000.0
        mock_mb.get_benefit.return_value = 0.4
        mock_mb.get_socket.return_value = "LGA 1700"
        mock_mb.get_pcie_version.return_value = 5.0
        mock_mb.get_phase.return_value = 12

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_mb_components.return_value = [mock_mb]
            with patch("dashboard.pages.heatmaps.get_cpu_socket_pcie", return_value=[]):
                result = get_mb_socket_pcie(db)
                assert len(result) == 1
                assert result[0]["name"] == "ASUS ROG Strix"
                assert result[0]["socket"] == "LGA 1700"


class TestComputeHeatmapBenefit:
    """Тесты для compute_heatmap_benefit."""

    def test_returns_none_when_no_cpus(self):
        """Возвращает None когда нет CPU."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.get_cpu_components", return_value=[]):
            result = compute_heatmap_benefit(db)
            assert result == (None, None, None)

    def test_returns_none_when_no_gpus(self):
        """Возвращает None когда нет GPU."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.get_cpu_components", return_value=[MagicMock()]):
            with patch("dashboard.pages.heatmaps.get_gpu_components", return_value=[]):
                result = compute_heatmap_benefit(db)
                assert result == (None, None, None)

    def test_returns_matrix_when_data_exists(self):
        """Возвращает матрицу когда есть данные."""
        db = MagicMock()
        mock_cpu = MagicMock()
        mock_cpu.name = "CPU 1"
        mock_cpu.get_benefit.return_value = 0.5
        mock_gpu = MagicMock()
        mock_gpu.name = "GPU 1"
        mock_gpu.get_benefit.return_value = 0.8

        with patch("dashboard.pages.heatmaps.get_cpu_components", return_value=[mock_cpu]):
            with patch("dashboard.pages.heatmaps.get_gpu_components", return_value=[mock_gpu]):
                with patch("dashboard.pages.heatmaps.HeatmapService.build_matrix", return_value=(["CPU 1"], ["GPU 1"], [[0.4]])):
                    result = compute_heatmap_benefit(db)
                    assert result == (["CPU 1"], ["GPU 1"], [[0.4]])


class TestComputeHeatmapOptimal:
    """Тесты для compute_heatmap_optimal."""

    def test_returns_none_when_no_cpus(self):
        """Возвращает None когда нет CPU."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.get_cpu_components", return_value=[]):
            result = compute_heatmap_optimal(db)
            assert result == (None, None, None)


class TestComputeHeatmapCombined:
    """Тесты для compute_heatmap_combined."""

    def test_returns_none_when_benefit_none(self):
        """Возвращает None когда benefit матрица None."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.compute_heatmap_benefit", return_value=(None, None, None)):
            result = compute_heatmap_combined(db)
            assert result == (None, None, None)


class TestComputeHeatmapCpuMbBenefit:
    """Тесты для compute_heatmap_cpu_mb_benefit."""

    def test_returns_none_when_no_cpus(self):
        """Возвращает None когда нет CPU."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.get_cpu_socket_pcie", return_value=[]):
            result = compute_heatmap_cpu_mb_benefit(db)
            assert result == (None, None, None)


class TestComputeHeatmapPower:
    """Тесты для compute_heatmap_power."""

    def test_returns_none_when_no_cpus(self):
        """Возвращает None когда нет CPU."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.get_cpu_socket_pcie", return_value=[]):
            result = compute_heatmap_power(db)
            assert result == (None, None, None)


class TestComputeHeatmapCombinedCpuMb:
    """Тесты для compute_heatmap_combined_cpu_mb."""

    def test_returns_none_when_benefit_none(self):
        """Возвращает None когда benefit матрица None."""
        db = MagicMock()
        with patch("dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit", return_value=(None, None, None)):
            result = compute_heatmap_combined_cpu_mb(db)
            assert result == (None, None, None)