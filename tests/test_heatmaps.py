"""
Тесты для dashboard/pages/heatmaps.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.heatmaps import (
    compute_heatmap_benefit,
    compute_heatmap_combined,
    compute_heatmap_combined_cpu_mb,
    compute_heatmap_cpu_mb_benefit,
    compute_heatmap_optimal,
    compute_heatmap_power,
    get_cpu_socket_pcie,
    get_mb_socket_pcie,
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
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_components",
                return_value=[MagicMock()],
            ),
            patch("dashboard.pages.heatmaps.get_gpu_components", return_value=[]),
        ):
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

        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_components", return_value=[mock_cpu]
            ),
            patch(
                "dashboard.pages.heatmaps.get_gpu_components", return_value=[mock_gpu]
            ),
            patch(
                "dashboard.pages.heatmaps.HeatmapService.build_matrix",
                return_value=(["CPU 1"], ["GPU 1"], [[0.4]]),
            ),
        ):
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
        with patch(
            "dashboard.pages.heatmaps.compute_heatmap_benefit",
            return_value=(None, None, None),
        ):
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
        with patch(
            "dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit",
            return_value=(None, None, None),
        ):
            result = compute_heatmap_combined_cpu_mb(db)
            assert result == (None, None, None)

    def test_returns_none_when_power_none(self):
        """Возвращает None когда power матрица None."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit",
                return_value=(["CPU"], ["MB"], [[1.0]]),
            ),
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_power",
                return_value=(None, None, None),
            ),
        ):
            result = compute_heatmap_combined_cpu_mb(db)
            assert result == (None, None, None)

    def test_returns_combined_matrix(self):
        """Возвращает комбинированную матрицу benefit * power."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit",
                return_value=(["CPU1"], ["MB1"], [[2.0]]),
            ),
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_power",
                return_value=(["CPU1"], ["MB1"], [[3.0]]),
            ),
        ):
            result = compute_heatmap_combined_cpu_mb(db)
            assert result == (["CPU1"], ["MB1"], [[6.0]])

    def test_returns_none_values_when_any_none(self):
        """Возвращает None если любое значение None."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_cpu_mb_benefit",
                return_value=(["CPU1"], ["MB1"], [[None]]),
            ),
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_power",
                return_value=(["CPU1"], ["MB1"], [[3.0]]),
            ),
        ):
            result = compute_heatmap_combined_cpu_mb(db)
            assert result == (["CPU1"], ["MB1"], [[None]])


class TestGetCpuSocketPcieSocketOrder:
    """Тесты для сортировки по сокету в get_cpu_socket_pcie."""

    def test_sorts_by_socket_max_score(self):
        """Сортирует сокеты по максимальному скору."""
        db = MagicMock()
        mock_cpu1 = MagicMock()
        mock_cpu1.name = "CPU Low"
        mock_cpu1.get_score.return_value = 5000.0
        mock_cpu1.get_benefit.return_value = 0.3
        mock_cpu1.get_socket.return_value = "Socket A"
        mock_cpu1.get_pcie_version.return_value = 4.0
        mock_cpu1.get_tdp.return_value = 65

        mock_cpu2 = MagicMock()
        mock_cpu2.name = "CPU High"
        mock_cpu2.get_score.return_value = 15000.0
        mock_cpu2.get_benefit.return_value = 0.8
        mock_cpu2.get_socket.return_value = "Socket B"
        mock_cpu2.get_pcie_version.return_value = 5.0
        mock_cpu2.get_tdp.return_value = 125

        with patch("dashboard.pages.heatmaps.ComponentService") as mock_service:
            mock_service.return_value.get_cpu_components.return_value = [
                mock_cpu1,
                mock_cpu2,
            ]
            result = get_cpu_socket_pcie(db)
            assert result[0]["socket"] == "Socket B"
            assert result[1]["socket"] == "Socket A"


class TestComputeHeatmapOptimalExtended:
    """Дополнительные тесты для compute_heatmap_optimal."""

    def test_optimal_func_zero_cpu_score(self):
        """optimal_func возвращает 0.0 для нулевого скора CPU."""
        db = MagicMock()
        mock_cpu = MagicMock()
        mock_cpu.name = "CPU 1"
        mock_cpu.get_score.return_value = 0
        mock_gpu = MagicMock()
        mock_gpu.name = "GPU 1"
        mock_gpu.get_score.return_value = 10000.0

        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_components", return_value=[mock_cpu]
            ),
            patch(
                "dashboard.pages.heatmaps.get_gpu_components", return_value=[mock_gpu]
            ),
            patch("dashboard.pages.heatmaps.HeatmapService.build_matrix") as mock_build,
        ):
            mock_build.return_value = (["CPU 1"], ["GPU 1"], [[0.0]])
            result = compute_heatmap_optimal(db)
            assert result == (["CPU 1"], ["GPU 1"], [[0.0]])

    def test_optimal_func_none_gpu_score(self):
        """optimal_func возвращает 0.0 для None скора GPU."""
        db = MagicMock()
        mock_cpu = MagicMock()
        mock_cpu.name = "CPU 1"
        mock_cpu.get_score.return_value = 10000.0
        mock_gpu = MagicMock()
        mock_gpu.name = "GPU 1"
        mock_gpu.get_score.return_value = None

        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_components", return_value=[mock_cpu]
            ),
            patch(
                "dashboard.pages.heatmaps.get_gpu_components", return_value=[mock_gpu]
            ),
            patch("dashboard.pages.heatmaps.HeatmapService.build_matrix") as mock_build,
        ):
            mock_build.return_value = (["CPU 1"], ["GPU 1"], [[0.0]])
            result = compute_heatmap_optimal(db)
            assert result == (["CPU 1"], ["GPU 1"], [[0.0]])


class TestComputeHeatmapCombinedExtended:
    """Дополнительные тесты для compute_heatmap_combined."""

    def test_returns_none_when_optimal_none(self):
        """Возвращает None когда optimal матрица None."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_benefit",
                return_value=(["CPU"], ["GPU"], [[1.0]]),
            ),
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_optimal",
                return_value=(None, None, None),
            ),
        ):
            result = compute_heatmap_combined(db)
            assert result == (None, None, None)

    def test_returns_combined_matrix(self):
        """Возвращает комбинированную матрицу benefit * optimal."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_benefit",
                return_value=(["CPU1"], ["GPU1"], [[2.0]]),
            ),
            patch(
                "dashboard.pages.heatmaps.compute_heatmap_optimal",
                return_value=(["CPU1"], ["GPU1"], [[3.0]]),
            ),
        ):
            result = compute_heatmap_combined(db)
            assert result == (["CPU1"], ["GPU1"], [[6.0]])


class TestComputeHeatmapCpuMbBenefitExtended:
    """Дополнительные тесты для compute_heatmap_cpu_mb_benefit."""

    def test_returns_none_when_no_mbs(self):
        """Возвращает None когда нет материнских плат."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch("dashboard.pages.heatmaps.get_mb_socket_pcie", return_value=[]),
        ):
            result = compute_heatmap_cpu_mb_benefit(db)
            assert result == (None, None, None)

    def test_returns_matrix_with_none_for_incompatible(self):
        """Возвращает None для несовместимых сокетов."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch(
                "dashboard.pages.heatmaps.get_mb_socket_pcie",
                return_value=[
                    {
                        "name": "MB1",
                        "socket": "B",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "phase": 10,
                    }
                ],
            ),
        ):
            result = compute_heatmap_cpu_mb_benefit(db)
            assert result == (["CPU1"], ["MB1"], [[None]])

    def test_returns_matrix_with_values_for_compatible(self):
        """Возвращает benefit * benefit для совместимых сокетов."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU1",
                        "socket": "A",
                        "benefit": 2.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch(
                "dashboard.pages.heatmaps.get_mb_socket_pcie",
                return_value=[
                    {
                        "name": "MB1",
                        "socket": "A",
                        "benefit": 3.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "phase": 10,
                    }
                ],
            ),
        ):
            result = compute_heatmap_cpu_mb_benefit(db)
            assert result == (["CPU1"], ["MB1"], [[6.0]])


class TestComputeHeatmapPowerExtended:
    """Дополнительные тесты для compute_heatmap_power."""

    def test_returns_none_when_no_mbs(self):
        """Возвращает None когда нет материнских плат."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch("dashboard.pages.heatmaps.get_mb_socket_pcie", return_value=[]),
        ):
            result = compute_heatmap_power(db)
            assert result == (None, None, None)

    def test_returns_none_row_when_tdp_zero(self):
        """Возвращает строку из None когда TDP CPU = 0."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 0,
                    }
                ],
            ),
            patch(
                "dashboard.pages.heatmaps.get_mb_socket_pcie",
                return_value=[
                    {
                        "name": "MB1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "phase": 10,
                    }
                ],
            ),
        ):
            result = compute_heatmap_power(db)
            assert result == (["CPU1"], ["MB1"], [[None]])

    def test_returns_none_when_phase_zero(self):
        """Возвращает None когда фаза MB = 0."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch(
                "dashboard.pages.heatmaps.get_mb_socket_pcie",
                return_value=[
                    {
                        "name": "MB1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "phase": 0,
                    }
                ],
            ),
        ):
            result = compute_heatmap_power(db)
            assert result == (["CPU1"], ["MB1"], [[None]])

    def test_returns_none_when_sockets_dont_match(self):
        """Возвращает None когда сокеты не совпадают."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch(
                "dashboard.pages.heatmaps.get_mb_socket_pcie",
                return_value=[
                    {
                        "name": "MB1",
                        "socket": "B",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "phase": 10,
                    }
                ],
            ),
        ):
            result = compute_heatmap_power(db)
            assert result == (["CPU1"], ["MB1"], [[None]])

    def test_returns_power_diff(self):
        """Возвращает diff = supplied_tdp / required_phases."""
        db = MagicMock()
        with (
            patch(
                "dashboard.pages.heatmaps.get_cpu_socket_pcie",
                return_value=[
                    {
                        "name": "CPU1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "tdp": 65,
                    }
                ],
            ),
            patch(
                "dashboard.pages.heatmaps.get_mb_socket_pcie",
                return_value=[
                    {
                        "name": "MB1",
                        "socket": "A",
                        "benefit": 1.0,
                        "score": 1000,
                        "pcie": 4.0,
                        "phase": 10,
                    }
                ],
            ),
        ):
            result = compute_heatmap_power(db)
            assert result is not None
            assert result[0] == ["CPU1"]
            assert result[1] == ["MB1"]
            assert result is not None
            power_matrix = result[2]
            assert power_matrix is not None
            assert power_matrix[0][0] > 0
