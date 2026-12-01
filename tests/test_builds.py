"""Тесты для функций подбора сборок по бюджету (эпик 8)."""

import json
import sys
import os
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dnsight.core.database import SessionLocal
from dnsight.core.models import ProductType, Model
from sqlalchemy import text

from dashboard.pages.builds import (
    select_builds_by_budget,
    _select_best_by_criterion,
    _filter_by_budget,
    _socket_match,
    save_build,
    load_saved_builds,
    delete_saved_build,
    get_build_components_from_saved,
)
from dnsight.core.models import SavedBuild


def _create_test_db():
    """Создает тестовую БД с таблицей saved_builds."""
    db = SessionLocal()
    db.execute(text("PRAGMA busy_timeout = 30000"))
    # Создаем таблицу saved_builds если не существует
    db.execute(text("""
        CREATE TABLE IF NOT EXISTS saved_builds (
            id INTEGER PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            total_price FLOAT NOT NULL DEFAULT 0,
            total_benefit FLOAT NOT NULL DEFAULT 0,
            total_tdp INTEGER NOT NULL DEFAULT 0,
            recommended_psu_power INTEGER NOT NULL DEFAULT 0,
            components_json TEXT NOT NULL,
            created_at DATETIME,
            updated_at DATETIME
        )
    """))
    db.commit()
    return db


class TestFilterByBudget:
    """Тесты для _filter_by_budget."""

    def test_filters_by_max_price(self):
        components = [
            {"name": "A", "price": 100, "benefit": 1.0},
            {"name": "B", "price": 200, "benefit": 2.0},
            {"name": "C", "price": 300, "benefit": 3.0},
            {"name": "D", "price": 0, "benefit": 0.0},
            {"name": "E", "price": None, "benefit": 0.0},
        ]
        result = _filter_by_budget(components, 250)
        names = [c["name"] for c in result]
        assert "A" in names
        assert "B" in names
        assert "C" not in names
        assert "D" not in names
        assert "E" not in names

    def test_sorted_by_benefit_desc(self):
        components = [
            {"name": "A", "price": 100, "benefit": 1.0},
            {"name": "B", "price": 100, "benefit": 3.0},
            {"name": "C", "price": 100, "benefit": 2.0},
        ]
        result = _filter_by_budget(components, 200)
        assert result[0]["name"] == "B"
        assert result[1]["name"] == "C"
        assert result[2]["name"] == "A"


class TestSelectBestByCriterion:
    """Тесты для _select_best_by_criterion."""

    def test_benefit_criterion(self):
        components = [
            {"name": "A", "price": 100, "benefit": 1.0, "score": 1000},
            {"name": "B", "price": 100, "benefit": 5.0, "score": 500},
        ]
        result = _select_best_by_criterion(components, 200, criterion="benefit")
        assert result is not None
        assert result["name"] == "B"

    def test_performance_criterion(self):
        components = [
            {"name": "A", "price": 100, "benefit": 1.0, "score": 1000},
            {"name": "B", "price": 100, "benefit": 5.0, "score": 500},
        ]
        result = _select_best_by_criterion(components, 200, criterion="performance")
        assert result is not None
        assert result["name"] == "A"

    def test_balanced_criterion(self):
        components = [
            {"name": "A", "price": 100, "benefit": 1.0, "score": 1000},
            {"name": "B", "price": 100, "benefit": 5.0, "score": 500},
        ]
        result = _select_best_by_criterion(components, 200, criterion="balanced")
        assert result is not None
        assert result["name"] == "B"

    def test_exclude_names(self):
        components = [
            {"name": "A", "price": 100, "benefit": 1.0},
            {"name": "B", "price": 100, "benefit": 2.0},
        ]
        result = _select_best_by_criterion(components, 200, exclude_names={"B"})
        assert result is not None
        assert result["name"] == "A"

    def test_no_candidates(self):
        components = [
            {"name": "A", "price": 200, "benefit": 1.0},
        ]
        result = _select_best_by_criterion(components, 100)
        assert result is None


class TestSocketMatch:
    """Тесты для _socket_match."""

    def test_match(self):
        assert _socket_match("AM4", "AM4") is True

    def test_no_match(self):
        assert _socket_match("AM4", "LGA1700") is False

    def test_empty_socket(self):
        assert _socket_match("", "AM4") is False
        assert _socket_match("AM4", "") is False
        assert _socket_match(None, "AM4") is False


class TestSelectBuildsByBudget:
    """Тесты для select_builds_by_budget."""

    def _make_component(self, name, price, benefit, score=1000, **extra):
        comp = {"name": name, "price": price, "benefit": benefit, "score": score}
        comp.update(extra)
        return comp

    def test_returns_variants_within_budget(self):
        cpu = self._make_component("CPU-1", 10000, 5.0, score=10000, socket="AM4", tdp=65)
        gpu = self._make_component("GPU-1", 20000, 4.0, score=8000, power=150, gpu_length=250)
        mb = self._make_component("MB-1", 5000, 3.0, score=5000, socket="AM4", phase=8)
        ram = self._make_component("RAM-1", 3000, 2.0, score=3000)
        case = self._make_component("Case-1", 4000, 2.0, score=2000, gpu_length_max=300, cooler_height_max=150)
        cooler = self._make_component("Cooler-1", 2000, 1.0, score=1000, tdp=100)
        psu = self._make_component("PSU-1", 3000, 1.0, score=1000, power=500)
        storage = self._make_component("Storage-1", 2000, 1.0, score=500)

        variants = select_builds_by_budget(
            [cpu], [gpu], [mb], [ram], [case], [cooler], [psu], [storage],
            budget=50000, num_variants=1,
        )

        assert len(variants) == 1
        v = variants[0]
        assert v["total_price"] <= 50000
        assert v["total_benefit"] > 0
        assert "CPU" in v["components"]
        assert "GPU" in v["components"]
        assert "Motherboard" in v["components"]

    def test_socket_compatibility(self):
        cpu_am4 = self._make_component("CPU-AM4", 10000, 5.0, score=10000, socket="AM4", tdp=65)
        cpu_lga = self._make_component("CPU-LGA", 10000, 5.0, score=10000, socket="LGA1700", tdp=65)
        mb_am4 = self._make_component("MB-AM4", 5000, 3.0, score=5000, socket="AM4", phase=8)
        mb_lga = self._make_component("MB-LGA", 5000, 3.0, score=5000, socket="LGA1700", phase=8)
        gpu = self._make_component("GPU-1", 20000, 4.0, score=8000, power=150, gpu_length=250)
        ram = self._make_component("RAM-1", 3000, 2.0, score=3000)
        case = self._make_component("Case-1", 4000, 2.0, score=2000, gpu_length_max=300, cooler_height_max=150)
        cooler = self._make_component("Cooler-1", 2000, 1.0, score=1000, tdp=100)
        psu = self._make_component("PSU-1", 3000, 1.0, score=1000, power=500)
        storage = self._make_component("Storage-1", 2000, 1.0, score=500)

        variants = select_builds_by_budget(
            [cpu_am4, cpu_lga], [gpu], [mb_am4, mb_lga], [ram], [case], [cooler], [psu], [storage],
            budget=50000, num_variants=5,
        )

        for v in variants:
            cpu = v["components"]["CPU"]
            mb = v["components"]["Motherboard"]
            assert cpu["socket"] == mb["socket"]

    def test_budget_constraint(self):
        cpu = self._make_component("CPU-1", 40000, 5.0, score=10000, socket="AM4", tdp=65)
        gpu = self._make_component("GPU-1", 20000, 4.0, score=8000, power=150, gpu_length=250)
        mb = self._make_component("MB-1", 5000, 3.0, score=5000, socket="AM4", phase=8)
        ram = self._make_component("RAM-1", 3000, 2.0, score=3000)
        case = self._make_component("Case-1", 4000, 2.0, score=2000, gpu_length_max=300, cooler_height_max=150)
        cooler = self._make_component("Cooler-1", 2000, 1.0, score=1000, tdp=100)
        psu = self._make_component("PSU-1", 3000, 1.0, score=1000, power=500)
        storage = self._make_component("Storage-1", 2000, 1.0, score=500)

        variants = select_builds_by_budget(
            [cpu], [gpu], [mb], [ram], [case], [cooler], [psu], [storage],
            budget=10000, num_variants=1,
        )
        assert len(variants) == 0

    def test_optimization_criteria(self):
        cpu = self._make_component("CPU-1", 10000, 5.0, score=10000, socket="AM4", tdp=65)
        gpu = self._make_component("GPU-1", 20000, 4.0, score=8000, power=150, gpu_length=250)
        mb = self._make_component("MB-1", 5000, 3.0, score=5000, socket="AM4", phase=8)
        ram = self._make_component("RAM-1", 3000, 2.0, score=3000)
        case = self._make_component("Case-1", 4000, 2.0, score=2000, gpu_length_max=300, cooler_height_max=150)
        cooler = self._make_component("Cooler-1", 2000, 1.0, score=1000, tdp=100)
        psu = self._make_component("PSU-1", 3000, 1.0, score=1000, power=500)
        storage = self._make_component("Storage-1", 2000, 1.0, score=500)

        variants_benefit = select_builds_by_budget(
            [cpu], [gpu], [mb], [ram], [case], [cooler], [psu], [storage],
            budget=50000, num_variants=1, optimization_criterion="benefit",
        )
        variants_performance = select_builds_by_budget(
            [cpu], [gpu], [mb], [ram], [case], [cooler], [psu], [storage],
            budget=50000, num_variants=1, optimization_criterion="performance",
        )
        variants_balanced = select_builds_by_budget(
            [cpu], [gpu], [mb], [ram], [case], [cooler], [psu], [storage],
            budget=50000, num_variants=1, optimization_criterion="balanced",
        )

        assert len(variants_benefit) == 1
        assert len(variants_performance) == 1
        assert len(variants_balanced) == 1
        for v in [variants_benefit[0], variants_performance[0], variants_balanced[0]]:
            assert "total_price" in v
            assert "total_benefit" in v
            assert "total_tdp" in v
            assert "recommended_psu_power" in v
            assert "components" in v


class TestSaveLoadDeleteBuild:
    """Тесты для сохранения/загрузки/удаления сборок."""

    def setup_method(self):
        self.db = _create_test_db()
        self.db.execute(text("DELETE FROM saved_builds"))
        self.db.commit()

    def teardown_method(self):
        self.db.execute(text("DELETE FROM saved_builds"))
        self.db.commit()
        self.db.close()

    def test_save_and_load_build(self):
        variant = {
            "total_price": 50000,
            "total_benefit": 15.0,
            "total_tdp": 215,
            "recommended_psu_power": 322,
            "components": {
                "CPU": {"name": "CPU-1", "price": 10000, "benefit": 5.0, "score": 10000},
                "GPU": {"name": "GPU-1", "price": 20000, "benefit": 4.0, "score": 8000},
            },
        }

        save_build(self.db, "Тестовая сборка", variant)
        builds = load_saved_builds(self.db)
        assert len(builds) == 1
        assert builds[0].name == "Тестовая сборка"
        assert builds[0].total_price == 50000
        assert builds[0].total_benefit == 15.0

        components = get_build_components_from_saved(builds[0])
        assert "CPU" in components
        assert components["CPU"]["name"] == "CPU-1"

    def test_delete_build(self):
        variant = {
            "total_price": 50000,
            "total_benefit": 15.0,
            "total_tdp": 215,
            "recommended_psu_power": 322,
            "components": {},
        }

        save_build(self.db, "Для удаления", variant)
        builds = load_saved_builds(self.db)
        assert len(builds) == 1

        delete_saved_build(self.db, builds[0].id)
        builds = load_saved_builds(self.db)
        assert len(builds) == 0

    def test_update_existing_build(self):
        variant1 = {
            "total_price": 50000,
            "total_benefit": 15.0,
            "total_tdp": 215,
            "recommended_psu_power": 322,
            "components": {"CPU": {"name": "CPU-1", "price": 10000, "benefit": 5.0, "score": 10000}},
        }
        variant2 = {
            "total_price": 60000,
            "total_benefit": 20.0,
            "total_tdp": 250,
            "recommended_psu_power": 375,
            "components": {"CPU": {"name": "CPU-2", "price": 15000, "benefit": 6.0, "score": 12000}},
        }

        save_build(self.db, "Обновляемая", variant1)
        save_build(self.db, "Обновляемая", variant2)

        builds = load_saved_builds(self.db)
        assert len(builds) == 1
        assert builds[0].total_price == 60000
        assert builds[0].total_benefit == 20.0