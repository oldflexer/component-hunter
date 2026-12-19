"""
Тесты для dashboard/pages/builds.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.builds import (
    _filter_by_budget,
    _select_best_by_criterion,
    _socket_match,
    calculate_combined_gpu,
    calculate_combined_mb,
    delete_saved_build,
    get_all_last_prices,
    get_build_components_from_saved,
    get_case_data,
    get_cooler_data,
    get_cpu_data,
    get_gpu_data,
    get_mb_data,
    get_psu_data,
    get_ram_data,
    get_storage_data,
    load_saved_builds,
    render,
    render_budget_tab,
    render_cpu_gpu_tab,
    render_cpu_mb_tab,
    render_saved_builds_tab,
    save_build,
    select_builds_by_budget,
)


class TestGetAllLastPrices:
    """Тесты для get_all_last_prices."""

    def test_empty_list(self):
        """Пустой список возвращает пустой dict."""
        db = MagicMock()
        result = get_all_last_prices(db, [])
        assert result == {}

    def test_with_prices(self):
        """Возвращает цены для продуктов."""
        db = MagicMock()
        mock_query = MagicMock()
        mock_query.join.return_value.all.return_value = [(1, 1000.0), (2, 2000.0)]
        db.query.return_value = mock_query

        result = get_all_last_prices(db, [1, 2])
        assert result == {1: 1000.0, 2: 2000.0}


class TestCalculateCombinedGpu:
    """Тесты для calculate_combined_gpu."""

    def test_none_scores(self):
        """Noneスコ어 возвращает 0.0."""
        result = calculate_combined_gpu(0.5, 0.8, 1.0, 1.0, None, 5000.0)
        assert result == 0.0
        result = calculate_combined_gpu(0.5, 0.8, 1.0, 1.0, 5000.0, None)
        assert result == 0.0

    def test_normal_calculation(self):
        """Нормальный расчет комбинированного скора."""
        result = calculate_combined_gpu(0.5, 0.8, 1.0, 1.0, 5000.0, 8000.0)
        assert result > 0
        assert result != float("inf")

    def test_inf_replacement(self):
        """Замена inf на INF_REPLACEMENT."""
        result = calculate_combined_gpu(0.5, 0.8, 1.0, 1.0, 5000.0, 4000.0)
        assert result != float("inf")


class TestCalculateCombinedMb:
    """Тесты для calculate_combined_mb."""

    def test_zero_values(self):
        """Нулевые значения возвращают 0.0."""
        result = calculate_combined_mb(0.5, 0.8, 0, 10)
        assert result == 0.0
        result = calculate_combined_mb(0.5, 0.8, 65, 0)
        assert result == 0.0

    def test_normal_calculation(self):
        """Нормальный расчет комбинированного скора."""
        result = calculate_combined_mb(0.5, 0.8, 65, 10)
        assert result > 0


class TestFilterByBudget:
    """Тесты для _filter_by_budget."""

    def test_empty_components(self):
        """Пустой список компонентов."""
        result = _filter_by_budget([], 1000)
        assert result == []

    def test_filter_by_price(self):
        """Фильтрация по цене."""
        components = [
            {"name": "A", "price": 500, "benefit": 0.5},
            {"name": "B", "price": 1500, "benefit": 0.8},
            {"name": "C", "price": 0, "benefit": 0.9},
            {"name": "D", "price": None, "benefit": 0.7},
        ]
        result = _filter_by_budget(components, 1000)
        assert len(result) == 1
        assert result[0]["name"] == "A"


class TestSocketMatch:
    """Тесты для _socket_match."""

    def test_match(self):
        """Совпадающие сокеты."""
        assert _socket_match("AM4", "AM4") is True

    def test_no_match(self):
        """Разные сокеты."""
        assert _socket_match("AM4", "LGA1700") is False

    def test_none_socket(self):
        """None сокет."""
        assert _socket_match(None, "AM4") is False
        assert _socket_match("AM4", None) is False
        assert _socket_match(None, None) is False


class TestSelectBestByCriterion:
    """Тесты для _select_best_by_criterion."""

    def test_empty_candidates(self):
        """Нет подходящих кандидатов."""
        components = [
            {"name": "A", "price": 2000, "benefit": 0.5, "score": 5000},
        ]
        result = _select_best_by_criterion(components, 1000)
        assert result is None

    def test_benefit_criterion(self):
        """Критерий benefit."""
        components = [
            {"name": "A", "price": 500, "benefit": 0.3, "score": 5000},
            {"name": "B", "price": 500, "benefit": 0.8, "score": 4000},
        ]
        result = _select_best_by_criterion(components, 1000, criterion="benefit")
        assert result is not None
        assert result["name"] == "B"

    def test_performance_criterion(self):
        """Критерий performance."""
        components = [
            {"name": "A", "price": 500, "benefit": 0.8, "score": 4000},
            {"name": "B", "price": 500, "benefit": 0.3, "score": 5000},
        ]
        result = _select_best_by_criterion(components, 1000, criterion="performance")
        assert result is not None
        assert result["name"] == "B"

    def test_balanced_criterion(self):
        """Критерий balanced."""
        components = [
            {"name": "A", "price": 500, "benefit": 0.8, "score": 4000},
            {"name": "B", "price": 500, "benefit": 0.5, "score": 5000},
        ]
        result = _select_best_by_criterion(components, 1000, criterion="balanced")
        assert result is not None


class TestSaveBuild:
    """Тесты для save_build."""

    def test_save_new_build(self):
        """Сохранение новой сборки."""
        db = MagicMock()
        db.query.return_value.filter_by.return_value.first.return_value = None
        variant = {
            "total_price": 100000.0,
            "total_benefit": 5.5,
            "total_tdp": 450,
            "recommended_psu_power": 600,
            "components": {
                "CPU": {
                    "name": "Test CPU",
                    "price": 50000,
                    "benefit": 2.5,
                    "score": 5000,
                    "image_url": None,
                },
                "GPU": {
                    "name": "Test GPU",
                    "price": 50000,
                    "benefit": 3.0,
                    "score": 8000,
                    "image_url": None,
                },
            },
        }
        save_build(db, "Test Build", variant)
        db.add.assert_called()
        db.commit.assert_called()

    def test_save_existing_build(self):
        """Обновление существующей сборки."""
        db = MagicMock()
        existing = MagicMock()
        db.query.return_value.filter_by.return_value.first.return_value = existing
        variant = {
            "total_price": 100000.0,
            "total_benefit": 5.5,
            "total_tdp": 450,
            "recommended_psu_power": 600,
            "components": {
                "CPU": {
                    "name": "Test CPU",
                    "price": 50000,
                    "benefit": 2.5,
                    "score": 5000,
                    "image_url": None,
                },
            },
        }
        save_build(db, "Test Build", variant)
        assert existing.total_price == 100000.0
        db.commit.assert_called()


class TestLoadSavedBuilds:
    """Тесты для load_saved_builds."""

    def test_load_builds(self):
        """Загрузка сохраненных сборок."""
        db = MagicMock()
        mock_builds = [MagicMock(), MagicMock()]
        db.query.return_value.order_by.return_value.all.return_value = mock_builds
        result = load_saved_builds(db)
        assert result == mock_builds


class TestDeleteSavedBuild:
    """Тесты для delete_saved_build."""

    def test_delete_build(self):
        """Удаление сохраненной сборки."""
        db = MagicMock()
        mock_build = MagicMock()
        mock_build.name = "Test Build"
        db.query.return_value.filter_by.return_value.first.return_value = mock_build
        delete_saved_build(db, 1)
        db.delete.assert_called_with(mock_build)
        db.commit.assert_called()


class TestGetBuildComponentsFromSaved:
    """Тесты для get_build_components_from_saved."""

    def test_get_components(self):
        """Получение компонентов из сохраненной сборки."""
        build = MagicMock()
        build.components_json = '{"CPU": {"name": "Test CPU", "price": 50000}}'
        result = get_build_components_from_saved(build)
        assert result == {"CPU": {"name": "Test CPU", "price": 50000}}

    def test_exclude_names(self):
        """Исключение имен."""
        components = [
            {"name": "A", "price": 500, "benefit": 0.8},
            {"name": "B", "price": 500, "benefit": 0.5},
        ]
        result = _select_best_by_criterion(components, 1000, exclude_names={"A"})
        assert result is not None
        assert result["name"] == "B"

    def test_price_filter(self):
        """Фильтрация по цене."""
        components = [
            {"name": "A", "price": 2000, "benefit": 0.8},
            {"name": "B", "price": 500, "benefit": 0.5},
        ]
        result = _select_best_by_criterion(components, 1000)
        assert result is not None
        assert result["name"] == "B"

    def test_sorted_by_benefit(self):
        """Сортировка по benefit по убыванию."""
        components = [
            {"name": "A", "price": 500, "benefit": 0.3},
            {"name": "B", "price": 500, "benefit": 0.8},
            {"name": "C", "price": 500, "benefit": 0.5},
        ]
        result = _filter_by_budget(components, 1000)
        assert result[0]["name"] == "B"
        assert result[1]["name"] == "C"
        assert result[2]["name"] == "A"


class TestGetCpuData:
    """Тесты для get_cpu_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_cpu_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные CPU с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_cpu = MagicMock()
        mock_cpu.name = "Test CPU"
        mock_cpu.get_score.return_value = 5000.0
        mock_cpu.get_benefit.return_value = 0.5
        mock_cpu.get_socket.return_value = "AM4"
        mock_cpu.get_tdp.return_value = 65
        mock_product = MagicMock()
        mock_product.id = 1
        mock_product.image_url = "http://example.com/cpu.jpg"
        mock_cpu._product = mock_product

        mock_service.get_cpu_components.return_value = [mock_cpu]
        mock_get_prices.return_value = {1: 10000.0}

        result = get_cpu_data(MagicMock())
        assert len(result) == 1
        assert result[0]["name"] == "Test CPU"
        assert result[0]["score"] == 5000.0
        assert result[0]["price"] == 10000.0
        assert result[0]["socket"] == "AM4"
        assert result[0]["tdp"] == 65
        assert result[0]["image_url"] == "http://example.com/cpu.jpg"


class TestGetGpuData:
    """Тесты для get_gpu_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_gpu_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные GPU с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_gpu = MagicMock()
        mock_gpu.name = "Test GPU"
        mock_gpu.get_score.return_value = 8000.0
        mock_gpu.get_benefit.return_value = 0.8
        mock_gpu.get_power.return_value = 200
        mock_gpu.get_length.return_value = 300
        mock_product = MagicMock()
        mock_product.id = 2
        mock_product.image_url = "http://example.com/gpu.jpg"
        mock_gpu._product = mock_product

        mock_service.get_gpu_components.return_value = [mock_gpu]
        mock_get_prices.return_value = {2: 50000.0}

        result = get_gpu_data(MagicMock())
        assert len(result) == 1
        assert result[0]["name"] == "Test GPU"
        assert result[0]["score"] == 8000.0
        assert result[0]["price"] == 50000.0
        assert result[0]["power"] == 200
        assert result[0]["gpu_length"] == 300
        assert result[0]["image_url"] == "http://example.com/gpu.jpg"


class TestGetMbData:
    """Тесты для get_mb_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_mb_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные материнских плат с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_mb = MagicMock()
        mock_mb.name = "Test MB"
        mock_mb.get_benefit.return_value = 0.6
        mock_mb.get_socket.return_value = "AM4"
        mock_mb.get_phase.return_value = 10
        mock_mb.get_score.return_value = 3000.0
        mock_mb.product_id = 3

        mock_service.get_mb_components.return_value = [mock_mb]
        mock_get_prices.return_value = {3: 15000.0}

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = get_mb_data(mock_db)
        assert len(result) == 1
        assert result[0]["name"] == "Test MB"
        assert result[0]["socket"] == "AM4"
        assert result[0]["phase"] == 10
        assert result[0]["price"] == 15000.0


class TestGetRamData:
    """Тесты для get_ram_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_ram_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные ОЗУ с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_ram = MagicMock()
        mock_ram.name = "Test RAM"
        mock_ram.get_score.return_value = 4000.0
        mock_ram.get_benefit.return_value = 0.7
        mock_product = MagicMock()
        mock_product.id = 4
        mock_product.image_url = "http://example.com/ram.jpg"
        mock_ram._product = mock_product

        mock_service.get_ram_components.return_value = [mock_ram]
        mock_get_prices.return_value = {4: 5000.0}

        result = get_ram_data(MagicMock())
        assert len(result) == 1
        assert result[0]["name"] == "Test RAM"
        assert result[0]["score"] == 4000.0
        assert result[0]["price"] == 5000.0


class TestGetCaseData:
    """Тесты для get_case_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_case_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные корпусов с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_case = MagicMock()
        mock_case.name = "Test Case"
        mock_case.get_score.return_value = 2000.0
        mock_case.get_benefit.return_value = 0.4
        mock_case.get_gpu_length_max.return_value = 350
        mock_case.get_cooler_height_max.return_value = 160
        mock_case.product_id = 5

        mock_service.get_case_components.return_value = [mock_case]
        mock_get_prices.return_value = {5: 8000.0}

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = get_case_data(mock_db)
        assert len(result) == 1
        assert result[0]["name"] == "Test Case"
        assert result[0]["gpu_length_max"] == 350
        assert result[0]["cooler_height_max"] == 160
        assert result[0]["price"] == 8000.0


class TestGetCoolerData:
    """Тесты для get_cooler_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_cooler_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные кулеров с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_cooler = MagicMock()
        mock_cooler.name = "Test Cooler"
        mock_cooler.get_score.return_value = 1500.0
        mock_cooler.get_benefit.return_value = 0.3
        mock_cooler.get_tdp.return_value = 120
        mock_cooler.product_id = 6

        mock_service.get_cooler_components.return_value = [mock_cooler]
        mock_get_prices.return_value = {6: 3000.0}

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = get_cooler_data(mock_db)
        assert len(result) == 1
        assert result[0]["name"] == "Test Cooler"
        assert result[0]["tdp"] == 120
        assert result[0]["price"] == 3000.0


class TestGetPsuData:
    """Тесты для get_psu_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_psu_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные БП с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_psu = MagicMock()
        mock_psu.name = "Test PSU"
        mock_psu.get_score.return_value = 2500.0
        mock_psu.get_benefit.return_value = 0.5
        mock_psu.get_power.return_value = 600
        mock_product = MagicMock()
        mock_product.id = 7
        mock_product.image_url = "http://example.com/psu.jpg"
        mock_psu._product = mock_product

        mock_service.get_psu_components.return_value = [mock_psu]
        mock_get_prices.return_value = {7: 7000.0}

        result = get_psu_data(MagicMock())
        assert len(result) == 1
        assert result[0]["name"] == "Test PSU"
        assert result[0]["power"] == 600
        assert result[0]["price"] == 7000.0


class TestGetStorageData:
    """Тесты для get_storage_data."""

    @patch("dashboard.pages.builds.ComponentService")
    @patch("dashboard.pages.builds.get_all_last_prices")
    def test_get_storage_data(self, mock_get_prices, mock_service_class):
        """Возвращает данные накопителей с ценами."""
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service

        mock_storage = MagicMock()
        mock_storage.name = "Test SSD"
        mock_storage.get_score.return_value = 1800.0
        mock_storage.get_benefit.return_value = 0.4
        mock_product = MagicMock()
        mock_product.id = 8
        mock_product.image_url = "http://example.com/ssd.jpg"
        mock_storage._product = mock_product

        mock_service.get_storage_components.return_value = [mock_storage]
        mock_get_prices.return_value = {8: 6000.0}

        result = get_storage_data(MagicMock())
        assert len(result) == 1
        assert result[0]["name"] == "Test SSD"
        assert result[0]["price"] == 6000.0


class TestSelectBuildsByBudget:
    """Тесты для select_builds_by_budget."""

    def test_zero_budget(self):
        """Нулевой бюджет возвращает пустой список."""
        result = select_builds_by_budget([], [], [], [], [], [], [], [], 0)
        assert result == []

    def test_negative_budget(self):
        """Отрицательный бюджет возвращает пустой список."""
        result = select_builds_by_budget([], [], [], [], [], [], [], [], -100)
        assert result == []

    def test_missing_component_type(self):
        """Отсутствие какого-либо типа компонентов возвращает пустой список."""
        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
            }
        ]
        result = select_builds_by_budget(cpu_data, [], [], [], [], [], [], [], 10000)
        assert result == []

    def test_successful_build(self):
        """Успешный подбор сборки в рамках бюджета."""
        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
                "tdp": 65,
            }
        ]
        gpu_data = [
            {
                "name": "GPU1",
                "price": 500,
                "benefit": 0.8,
                "score": 8000,
                "power": 200,
                "gpu_length": 300,
            }
        ]
        mb_data = [
            {
                "name": "MB1",
                "price": 300,
                "benefit": 0.6,
                "socket": "AM4",
                "phase": 10,
                "score": 3000,
            }
        ]
        ram_data = [{"name": "RAM1", "price": 200, "benefit": 0.4, "score": 4000}]
        case_data = [
            {
                "name": "Case1",
                "price": 200,
                "benefit": 0.3,
                "score": 2000,
                "gpu_length_max": 350,
                "cooler_height_max": 160,
            }
        ]
        cooler_data = [
            {"name": "Cooler1", "price": 100, "benefit": 0.2, "score": 1500, "tdp": 120}
        ]
        psu_data = [
            {"name": "PSU1", "price": 200, "benefit": 0.5, "score": 2500, "power": 600}
        ]
        storage_data = [{"name": "SSD1", "price": 100, "benefit": 0.4, "score": 1800}]

        result = select_builds_by_budget(
            cpu_data,
            gpu_data,
            mb_data,
            ram_data,
            case_data,
            cooler_data,
            psu_data,
            storage_data,
            5000,
            num_variants=1,
            optimization_criterion="benefit",
        )
        assert len(result) == 1
        assert result[0]["total_price"] <= 5000
        assert "CPU" in result[0]["components"]
        assert "GPU" in result[0]["components"]
        assert "Motherboard" in result[0]["components"]
        assert "RAM" in result[0]["components"]
        assert "Case" in result[0]["components"]
        assert "Cooler" in result[0]["components"]
        assert "PSU" in result[0]["components"]
        assert "Storage" in result[0]["components"]

    def test_optimization_criterion_performance(self):
        """Критерий performance выбирает по score."""
        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
                "tdp": 65,
            }
        ]
        gpu_data = [
            {
                "name": "GPU1",
                "price": 500,
                "benefit": 0.8,
                "score": 8000,
                "power": 200,
                "gpu_length": 300,
            }
        ]
        mb_data = [
            {
                "name": "MB1",
                "price": 300,
                "benefit": 0.6,
                "socket": "AM4",
                "phase": 10,
                "score": 3000,
            }
        ]
        ram_data = [{"name": "RAM1", "price": 200, "benefit": 0.4, "score": 4000}]
        case_data = [
            {
                "name": "Case1",
                "price": 200,
                "benefit": 0.3,
                "score": 2000,
                "gpu_length_max": 350,
                "cooler_height_max": 160,
            }
        ]
        cooler_data = [
            {"name": "Cooler1", "price": 100, "benefit": 0.2, "score": 1500, "tdp": 120}
        ]
        psu_data = [
            {"name": "PSU1", "price": 200, "benefit": 0.5, "score": 2500, "power": 600}
        ]
        storage_data = [{"name": "SSD1", "price": 100, "benefit": 0.4, "score": 1800}]

        result = select_builds_by_budget(
            cpu_data,
            gpu_data,
            mb_data,
            ram_data,
            case_data,
            cooler_data,
            psu_data,
            storage_data,
            5000,
            num_variants=1,
            optimization_criterion="performance",
        )
        assert len(result) == 1
        assert result[0]["total_price"] <= 5000

    def test_optimization_criterion_balanced(self):
        """Критерий balanced."""
        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
                "tdp": 65,
            }
        ]
        gpu_data = [
            {
                "name": "GPU1",
                "price": 500,
                "benefit": 0.8,
                "score": 8000,
                "power": 200,
                "gpu_length": 300,
            }
        ]
        mb_data = [
            {
                "name": "MB1",
                "price": 300,
                "benefit": 0.6,
                "socket": "AM4",
                "phase": 10,
                "score": 3000,
            }
        ]
        ram_data = [{"name": "RAM1", "price": 200, "benefit": 0.4, "score": 4000}]
        case_data = [
            {
                "name": "Case1",
                "price": 200,
                "benefit": 0.3,
                "score": 2000,
                "gpu_length_max": 350,
                "cooler_height_max": 160,
            }
        ]
        cooler_data = [
            {"name": "Cooler1", "price": 100, "benefit": 0.2, "score": 1500, "tdp": 120}
        ]
        psu_data = [
            {"name": "PSU1", "price": 200, "benefit": 0.5, "score": 2500, "power": 600}
        ]
        storage_data = [{"name": "SSD1", "price": 100, "benefit": 0.4, "score": 1800}]

        result = select_builds_by_budget(
            cpu_data,
            gpu_data,
            mb_data,
            ram_data,
            case_data,
            cooler_data,
            psu_data,
            storage_data,
            5000,
            num_variants=1,
            optimization_criterion="balanced",
        )
        assert len(result) == 1
        assert result[0]["total_price"] <= 5000

    def test_no_compatible_mb(self):
        """Нет совместимой материнской платы по сокету."""
        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
                "tdp": 65,
            }
        ]
        gpu_data = [
            {
                "name": "GPU1",
                "price": 500,
                "benefit": 0.8,
                "score": 8000,
                "power": 200,
                "gpu_length": 300,
            }
        ]
        mb_data = [
            {
                "name": "MB1",
                "price": 300,
                "benefit": 0.6,
                "socket": "LGA1700",
                "phase": 10,
                "score": 3000,
            }
        ]
        ram_data = [{"name": "RAM1", "price": 200, "benefit": 0.4, "score": 4000}]
        case_data = [
            {
                "name": "Case1",
                "price": 200,
                "benefit": 0.3,
                "score": 2000,
                "gpu_length_max": 350,
                "cooler_height_max": 160,
            }
        ]
        cooler_data = [
            {"name": "Cooler1", "price": 100, "benefit": 0.2, "score": 1500, "tdp": 120}
        ]
        psu_data = [
            {"name": "PSU1", "price": 200, "benefit": 0.5, "score": 2500, "power": 600}
        ]
        storage_data = [{"name": "SSD1", "price": 100, "benefit": 0.4, "score": 1800}]

        result = select_builds_by_budget(
            cpu_data,
            gpu_data,
            mb_data,
            ram_data,
            case_data,
            cooler_data,
            psu_data,
            storage_data,
            5000,
            num_variants=1,
            optimization_criterion="benefit",
        )
        assert result == []
        assert result == []


class TestRenderCpuGpuTab:
    """Тесты для render_cpu_gpu_tab."""

    @patch("dashboard.pages.builds.st")
    def test_render_cpu_gpu_tab_empty(self, mock_st):
        """Пустые данные показывают warning."""
        render_cpu_gpu_tab([], [])
        mock_st.warning.assert_called_with("Нет данных о CPU или GPU")

    @patch("dashboard.pages.builds.st")
    def test_render_cpu_gpu_tab_with_data(self, mock_st):
        """С данными отображает заголовок и таблицу."""
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.number_input.return_value = 0
        mock_st.dataframe.return_value = None

        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
                "tdp": 65,
            }
        ]
        gpu_data = [
            {
                "name": "GPU1",
                "price": 500,
                "benefit": 0.8,
                "score": 8000,
                "power": 200,
                "gpu_length": 300,
            }
        ]

        render_cpu_gpu_tab(cpu_data, gpu_data)
        mock_st.header.assert_called_with("Подбор CPU + GPU")


class TestRenderCpuMbTab:
    """Тесты для render_cpu_mb_tab."""

    @patch("dashboard.pages.builds.st")
    def test_render_cpu_mb_tab_empty(self, mock_st):
        """Пустые данные показывают warning."""
        render_cpu_mb_tab([], [])
        mock_st.warning.assert_called_with("Нет данных о CPU или MB")

    @patch("dashboard.pages.builds.st")
    def test_render_cpu_mb_tab_with_data(self, mock_st):
        """С данными отображает заголовок."""
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.number_input.return_value = 0

        cpu_data = [
            {
                "name": "CPU1",
                "price": 500,
                "benefit": 0.5,
                "score": 5000,
                "socket": "AM4",
                "tdp": 65,
            }
        ]
        mb_data = [
            {
                "name": "MB1",
                "price": 300,
                "benefit": 0.6,
                "socket": "AM4",
                "phase": 10,
                "score": 3000,
            }
        ]

        render_cpu_mb_tab(cpu_data, mb_data)
        mock_st.header.assert_called_with("Подбор CPU + Motherboard")


class TestRenderBudgetTab:
    """Тесты для render_budget_tab."""

    @patch("dashboard.pages.builds.st")
    def test_render_budget_tab_no_variants(self, mock_st):
        """Когда сборок не найдено, показывается warning."""
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.number_input.side_effect = [100000, 3]
        mock_st.selectbox.return_value = "benefit"
        mock_st.button.return_value = True
        mock_st.warning = MagicMock()

        db = MagicMock()
        cpu_data = [{"name": "CPU", "price": 50000, "benefit": 0.5, "score": 5000, "socket": "AM4", "tdp": 65}]
        gpu_data = [{"name": "GPU", "price": 50000, "benefit": 0.8, "score": 8000, "power": 200, "gpu_length": 300}]
        mb_data = [{"name": "MB", "price": 10000, "benefit": 0.6, "socket": "AM4", "phase": 10, "score": 3000}]
        ram_data = [{"name": "RAM", "price": 5000, "benefit": 0.4, "score": 4000}]
        case_data = [{"name": "Case", "price": 3000, "benefit": 0.3, "gpu_length_max": 400, "cooler_height_max": 160}]
        cooler_data = [{"name": "Cooler", "price": 2000, "benefit": 0.2, "tdp": 100}]
        psu_data = [{"name": "PSU", "price": 3000, "benefit": 0.2, "power": 600}]
        storage_data = [{"name": "Storage", "price": 2000, "benefit": 0.1}]

        with patch("dashboard.pages.builds.select_builds_by_budget", return_value=[]):
            render_budget_tab(db, cpu_data, gpu_data, mb_data, ram_data, case_data, cooler_data, psu_data, storage_data)
            mock_st.warning.assert_called_with("Не удалось подобрать сборку в рамках указанного бюджета.")

    @patch("dashboard.pages.builds.st")
    def test_render_budget_tab_budget_zero(self, mock_st):
        """Бюджет 0 показывает warning."""
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.number_input.side_effect = [0, 3]
        mock_st.selectbox.return_value = "benefit"
        mock_st.button.return_value = True

        db = MagicMock()
        render_budget_tab(db, [], [], [], [], [], [], [], [])
        mock_st.warning.assert_called_with("Укажите бюджет больше 0.")


    @patch("dashboard.pages.builds.st")
    def test_render_budget_tab_with_variants(self, mock_st):
        """Когда найдены варианты, отображаются expander и метрики."""
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.number_input.side_effect = [100000, 3]
        mock_st.selectbox.return_value = "benefit"
        mock_st.button.side_effect = [True, False, False, False, False]

        mock_expander = MagicMock()
        mock_expander.__enter__ = MagicMock(return_value=mock_expander)
        mock_expander.__exit__ = MagicMock(return_value=False)
        mock_st.expander.return_value = mock_expander

        mock_st.columns.return_value = [MagicMock(), MagicMock()]

        variant = {
            "total_price": 85000.0,
            "total_benefit": 12.5,
            "total_tdp": 450,
            "recommended_psu_power": 600,
            "remaining_budget": 15000.0,
            "components": {
                "CPU": {"name": "Test CPU", "price": 30000, "benefit": 2.5, "score": 5000, "image_url": None},
                "GPU": {"name": "Test GPU", "price": 30000, "benefit": 3.0, "score": 8000, "image_url": None},
                "Motherboard": {"name": "Test MB", "price": 10000, "benefit": 2.0, "score": 3000, "image_url": None},
                "RAM": {"name": "Test RAM", "price": 5000, "benefit": 1.0, "score": 4000, "image_url": None},
                "Case": {"name": "Test Case", "price": 3000, "benefit": 0.5, "image_url": None},
                "Cooler": {"name": "Test Cooler", "price": 2000, "benefit": 0.3, "image_url": None},
                "PSU": {"name": "Test PSU", "price": 3000, "benefit": 0.4, "image_url": None},
                "Storage": {"name": "Test Storage", "price": 2000, "benefit": 0.2, "image_url": None},
            },
        }

        with (
            patch("dashboard.pages.builds.select_builds_by_budget", return_value=[variant]),
            patch("dashboard.pages.builds.safe_image"),
        ):
                render_budget_tab(MagicMock(), [], [], [], [], [], [], [], [])
                mock_st.subheader.assert_called()
                mock_st.metric.assert_called()



class TestRenderSavedBuildsTab:
    """Тесты для render_saved_builds_tab."""

    @patch("dashboard.pages.builds.st")
    def test_render_saved_builds_tab_empty(self, mock_st):
        """Когда нет сохраненных сборок, показывается info."""
        mock_st.info = MagicMock()
        db = MagicMock()
        with patch("dashboard.pages.builds.load_saved_builds", return_value=[]):
            render_saved_builds_tab(db)
            mock_st.info.assert_called()

    @patch("dashboard.pages.builds.st")
    def test_render_saved_builds_tab_with_builds(self, mock_st):
        """Отображает сохраненные сборки с кнопками редактирования и удаления."""
        def columns_side_effect(n):
            if isinstance(n, (list, tuple)):
                return [MagicMock() for _ in range(len(n))]
            return [MagicMock() for _ in range(n)]
        mock_st.columns.side_effect = columns_side_effect
        mock_st.button.side_effect = [False, False]

        mock_build = MagicMock()
        mock_build.name = "Test Build"
        mock_build.total_price = 85000.0
        mock_build.total_benefit = 12.5
        mock_build.total_tdp = 450
        mock_build.recommended_psu_power = 600
        mock_build.created_at = None
        mock_build.id = 1
        mock_build.components_json = '{"CPU": {"name": "Test CPU", "price": 30000, "benefit": 2.5}}'

        mock_expander = MagicMock()
        mock_expander.__enter__ = MagicMock(return_value=mock_expander)
        mock_expander.__exit__ = MagicMock(return_value=False)
        mock_st.expander.return_value = mock_expander

        db = MagicMock()
        with (
            patch("dashboard.pages.builds.load_saved_builds", return_value=[mock_build]),
            patch("dashboard.pages.builds.get_build_components_from_saved", return_value={"CPU": {"name": "Test CPU"}}),
            patch("dashboard.pages.builds.safe_image"),
        ):
                    render_saved_builds_tab(db)
                    mock_st.header.assert_called_with("Сохранённые сборки")


    @patch("dashboard.pages.builds.st")
    def test_render_saved_builds_tab_delete(self, mock_st):
        """Удаление сохраненной сборки."""
        def columns_side_effect(n):
            if isinstance(n, (list, tuple)):
                return [MagicMock() for _ in range(len(n))]
            return [MagicMock() for _ in range(n)]
        mock_st.columns.side_effect = columns_side_effect
        mock_st.button.side_effect = [False, True]

        mock_build = MagicMock()
        mock_build.name = "Test Build"
        mock_build.total_price = 85000.0
        mock_build.total_benefit = 12.5
        mock_build.total_tdp = 450
        mock_build.recommended_psu_power = 600
        mock_build.created_at = None
        mock_build.id = 1
        mock_build.components_json = '{"CPU": {"name": "Test CPU"}}'

        mock_expander = MagicMock()
        mock_expander.__enter__ = MagicMock(return_value=mock_expander)
        mock_expander.__exit__ = MagicMock(return_value=False)
        mock_st.expander.return_value = mock_expander

        db = MagicMock()
        with (
            patch("dashboard.pages.builds.load_saved_builds", return_value=[mock_build]),
            patch("dashboard.pages.builds.delete_saved_build") as mock_delete,
            patch("dashboard.pages.builds.get_build_components_from_saved", return_value={"CPU": {"name": "Test CPU"}}),
            patch("dashboard.pages.builds.safe_image"),
        ):
                        render_saved_builds_tab(db)
                        mock_delete.assert_called_with(db, 1)
                        mock_st.success.assert_called_with("Сборка удалена")



class TestRender:
    """Тесты для основной функции render."""

    @patch("dashboard.pages.builds.st")
    @patch("dashboard.pages.builds.ThreadPoolExecutor")
    def test_render(self, mock_executor, mock_st):
        """Основная функция рендерит вкладки."""
        mock_st.tabs.return_value = [MagicMock() for _ in range(5)]
        mock_st.markdown = MagicMock()

        mock_future = MagicMock()
        mock_future.result.return_value = []
        mock_executor.return_value.__enter__.return_value.submit.return_value = mock_future

        db = MagicMock()
        with (
            patch("dashboard.pages.builds.render_cpu_gpu_tab"),
            patch("dashboard.pages.builds.render_cpu_mb_tab"),
            patch("dashboard.pages.builds.render_budget_tab"),
            patch("dashboard.pages.builds.render_saved_builds_tab"),
            patch("dashboard.pages.builds.render_build_comparison_tab"),
        ):
                        render(db)
                        mock_st.tabs.assert_called()



class TestSelectBuildsByBudgetAltCase:
    """Тесты для альтернативного корпуса в select_builds_by_budget."""

    def test_alt_case_when_gpu_too_long(self):
        """Когда GPU не помещается в корпус, выбирается альтернативный."""
        cpu_data = [{
            "name": "CPU", "price": 10000, "benefit": 0.5, "score": 5000,
            "socket": "AM4", "tdp": 65,
        }]
        gpu_data = [{
            "name": "GPU", "price": 10000, "benefit": 0.8, "score": 8000,
            "power": 200, "gpu_length": 400,
        }]
        mb_data = [{
            "name": "MB", "price": 5000, "benefit": 0.4, "socket": "AM4",
            "phase": 10, "score": 3000,
        }]
        ram_data = [{"name": "RAM", "price": 5000, "benefit": 0.3, "score": 4000}]
        case_data = [
            {"name": "CaseSmall", "price": 3000, "benefit": 0.2, "gpu_length_max": 300, "cooler_height_max": 160},
            {"name": "CaseLarge", "price": 4000, "benefit": 0.3, "gpu_length_max": 500, "cooler_height_max": 160},
        ]
        cooler_data = [{"name": "Cooler", "price": 2000, "benefit": 0.1, "tdp": 100}]
        psu_data = [{"name": "PSU", "price": 3000, "benefit": 0.2, "power": 600}]
        storage_data = [{"name": "Storage", "price": 2000, "benefit": 0.1}]

        result = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data,
            cooler_data, psu_data, storage_data, 50000,
            num_variants=1, optimization_criterion="benefit",
        )
        assert len(result) >= 1
        case_name = result[0]["components"]["Case"]["name"]
        assert case_name == "CaseLarge"


class TestSelectBuildsByBudgetAltPsu:
    """Тесты для альтернативного БП в select_builds_by_budget."""

    def test_alt_psu_when_insufficient_power(self):
        """Когда БП недостаточно мощный, выбирается альтернативный."""
        cpu_data = [{
            "name": "CPU", "price": 10000, "benefit": 0.5, "score": 5000,
            "socket": "AM4", "tdp": 200,
        }]
        gpu_data = [{
            "name": "GPU", "price": 10000, "benefit": 0.8, "score": 8000,
            "power": 300, "gpu_length": 300,
        }]
        mb_data = [{
            "name": "MB", "price": 5000, "benefit": 0.4, "socket": "AM4",
            "phase": 10, "score": 3000,
        }]
        ram_data = [{"name": "RAM", "price": 5000, "benefit": 0.3, "score": 4000}]
        case_data = [{"name": "Case", "price": 3000, "benefit": 0.2, "gpu_length_max": 400, "cooler_height_max": 160}]
        cooler_data = [{"name": "Cooler", "price": 2000, "benefit": 0.1, "tdp": 100}]
        psu_data = [
            {"name": "PSUWeak", "price": 3000, "benefit": 0.2, "power": 300},
            {"name": "PSUStrong", "price": 4000, "benefit": 0.3, "power": 800},
        ]
        storage_data = [{"name": "Storage", "price": 2000, "benefit": 0.1}]

        result = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data,
            cooler_data, psu_data, storage_data, 60000,
            num_variants=1, optimization_criterion="benefit",
        )
        assert len(result) >= 1
        psu_name = result[0]["components"]["PSU"]["name"]
        assert psu_name == "PSUStrong"


class TestSelectBuildsByBudgetDuplicateCombo:
    """Тесты для дубликатов комбинаций в select_builds_by_budget."""

    def test_duplicate_combo_skipped(self):
        """Дубликаты комбинаций пропускаются."""
        cpu_data = [{
            "name": "CPU", "price": 10000, "benefit": 0.5, "score": 5000,
            "socket": "AM4", "tdp": 65,
        }]
        gpu_data = [{
            "name": "GPU", "price": 10000, "benefit": 0.8, "score": 8000,
            "power": 200, "gpu_length": 300,
        }]
        mb_data = [{
            "name": "MB", "price": 5000, "benefit": 0.4, "socket": "AM4",
            "phase": 10, "score": 3000,
        }]
        ram_data = [{"name": "RAM", "price": 5000, "benefit": 0.3, "score": 4000}]
        case_data = [{"name": "Case", "price": 3000, "benefit": 0.2, "gpu_length_max": 400, "cooler_height_max": 160}]
        cooler_data = [{"name": "Cooler", "price": 2000, "benefit": 0.1, "tdp": 100}]
        psu_data = [{"name": "PSU", "price": 3000, "benefit": 0.2, "power": 600}]
        storage_data = [{"name": "Storage", "price": 2000, "benefit": 0.1}]

        result = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data,
            cooler_data, psu_data, storage_data, 100000,
            num_variants=5, optimization_criterion="benefit",
        )
        combo_keys = []
        for v in result:
            key = tuple(sorted(c["name"] for c in v["components"].values()))
            combo_keys.append(key)
        assert len(combo_keys) == len(set(combo_keys))


class TestSelectBuildsByBudgetNoGpu:
    """Тесты когда GPU не найден в рамках бюджета."""

    def test_no_gpu_in_budget(self):
        """Когда нет GPU в рамках оставшегося бюджета."""
        cpu_data = [{
            "name": "CPU", "price": 45000, "benefit": 0.5, "score": 5000,
            "socket": "AM4", "tdp": 65,
        }]
        gpu_data = [{
            "name": "GPU", "price": 10000, "benefit": 0.8, "score": 8000,
            "power": 200, "gpu_length": 300,
        }]
        mb_data = [{
            "name": "MB", "price": 5000, "benefit": 0.4, "socket": "AM4",
            "phase": 10, "score": 3000,
        }]
        ram_data = [{"name": "RAM", "price": 5000, "benefit": 0.3, "score": 4000}]
        case_data = [{"name": "Case", "price": 3000, "benefit": 0.2, "gpu_length_max": 400, "cooler_height_max": 160}]
        cooler_data = [{"name": "Cooler", "price": 2000, "benefit": 0.1, "tdp": 100}]
        psu_data = [{"name": "PSU", "price": 3000, "benefit": 0.2, "power": 600}]
        storage_data = [{"name": "Storage", "price": 2000, "benefit": 0.1}]

        result = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data,
            cooler_data, psu_data, storage_data, 50000,
            num_variants=1, optimization_criterion="benefit",
        )
        assert result == []


class TestSelectBuildsByBudgetNoRam:
    """Тесты когда RAM не найден в рамках бюджета."""

    def test_no_ram_in_budget(self):
        """Когда нет RAM в рамках оставшегося бюджета."""
        cpu_data = [{
            "name": "CPU", "price": 10000, "benefit": 0.5, "score": 5000,
            "socket": "AM4", "tdp": 65,
        }]
        gpu_data = [{
            "name": "GPU", "price": 10000, "benefit": 0.8, "score": 8000,
            "power": 200, "gpu_length": 300,
        }]
        mb_data = [{
            "name": "MB", "price": 5000, "benefit": 0.4, "socket": "AM4",
            "phase": 10, "score": 3000,
        }]
        ram_data = [{"name": "RAM", "price": 40000, "benefit": 0.3, "score": 4000}]
        case_data = [{"name": "Case", "price": 3000, "benefit": 0.2, "gpu_length_max": 400, "cooler_height_max": 160}]
        cooler_data = [{"name": "Cooler", "price": 2000, "benefit": 0.1, "tdp": 100}]
        psu_data = [{"name": "PSU", "price": 3000, "benefit": 0.2, "power": 600}]
        storage_data = [{"name": "Storage", "price": 2000, "benefit": 0.1}]

        result = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data,
            cooler_data, psu_data, storage_data, 50000,
            num_variants=1, optimization_criterion="benefit",
        )
        assert result == []


class TestCalculateCombinedGpuEdgeCases:
    """Дополнительные тесты для calculate_combined_gpu."""

    def test_zero_diff_inf(self):
        """Когда diff = 0, возвращается INF_REPLACEMENT."""
        from dnsight.config.settings import INF_REPLACEMENT
        result = calculate_combined_gpu(0.5, 0.8, 1.0, 1.0, 5000.0, 6250.0)
        assert result == INF_REPLACEMENT


class TestCalculateCombinedMbEdgeCases:
    """Дополнительные тесты для calculate_combined_mb."""

    def test_zero_diff_inf(self):
        """Когда diff = 0, возвращается INF_REPLACEMENT."""
        result = calculate_combined_mb(0.5, 0.8, 65, 65 / 35.0)
        assert result != float("inf")
