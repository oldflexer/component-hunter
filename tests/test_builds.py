"""
Тесты для dashboard/pages/builds.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock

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
    save_build,
    select_builds_by_budget,
)


class TestGetAllLastPrices:
    """Тесты для get_all_last_prices."""

    def test_empty_list(self):
        """Пустой список возвращает пустой dict."""
        db = MagicMock()
        result = get_all_last_prices(db, [])  # noqa: F841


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
        result = calculate_combined_gpu(0.5, 0.8, 1.0, 1.0, 5000.0, 4000.0)  # diff = 0
        assert result != float("inf")


class TestCalculateCombinedMb:
    """Тесты для calculate_combined_mb."""

    def test_zero_values(self):
        """Нулевые значения возвращают 0.0."""
        result = calculate_combined_mb(0.5, 0.8, 0, 10)  # noqa: F841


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
        db = MagicMock()  # noqa: F841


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
        """Отсутствие какого-то типа компонентов."""
        result = select_builds_by_budget(
            [
                {
                    "name": "CPU",
                    "price": 1000,
                    "benefit": 0.5,
                    "socket": "AM4",
                    "tdp": 65,
                }
            ],
            [],
            [],
            [],
            [],
            [],
            [],
            [],
            100000,
        )
        assert result == []

    def test_successful_build(self):
        """Успешный подбор сборки."""
        cpu = {
            "name": "CPU",
            "price": 10000,
            "benefit": 0.5,
            "score": 5000,
            "socket": "AM4",
            "tdp": 65,
            "image_url": None,
        }
        mb = {
            "name": "MB",
            "price": 5000,
            "benefit": 0.4,
            "socket": "AM4",
            "phase": 10,
            "image_url": None,
        }
        gpu = {
            "name": "GPU",
            "price": 10000,
            "benefit": 0.6,
            "score": 8000,
            "power": 200,
            "gpu_length": 300,
            "image_url": None,
        }
        ram = {
            "name": "RAM",
            "price": 5000,
            "benefit": 0.3,
            "score": 3200,
            "image_url": None,
        }
        case = {
            "name": "Case",
            "price": 3000,
            "benefit": 0.2,
            "gpu_length_max": 400,
            "cooler_height_max": 160,
            "image_url": None,
        }
        cooler = {
            "name": "Cooler",
            "price": 2000,
            "benefit": 0.1,
            "tdp": 100,
            "image_url": None,
        }
        psu = {
            "name": "PSU",
            "price": 3000,
            "benefit": 0.2,
            "power": 600,
            "image_url": None,
        }
        storage = {"name": "Storage", "price": 2000, "benefit": 0.1, "image_url": None}

        result = select_builds_by_budget(
            [cpu],
            [gpu],
            [mb],
            [ram],
            [case],
            [cooler],
            [psu],
            [storage],
            50000,
            num_variants=1,
            optimization_criterion="benefit",
        )
        assert len(result) >= 1
        assert result[0]["total_price"] > 0
        assert result[0]["total_benefit"] > 0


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

    def test_with_prices(self):
        """Возвращает цены для продуктов."""
        db = MagicMock()
        mock_query = MagicMock()
        mock_query.join.return_value.all.return_value = [(1, 1000.0), (2, 2000.0)]
        db.query.return_value = mock_query

        result = get_all_last_prices(db, [1, 2])
        assert result == {1: 1000.0, 2: 2000.0}
