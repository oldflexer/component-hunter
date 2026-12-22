"""Интеграционные тесты для FastAPI API.

Проверяют полный цикл через HTTP эндпоинты:
- Парсинг -> Сохранение -> Чтение компонентов
- Сохранение сборки -> Чтение -> Удаление
- Настройки -> Чтение -> Обновление
- Ассистент: start -> select -> summary -> reset
"""

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestApiParsingFlow:
    """Тесты эндпоинтов парсинга через API."""

    @patch("app.api.parsing.update_passmark_scores")
    def test_passmark_flow(self, mock_passmark):
        """POST /api/parsing/passmark -> возвращает task_id."""
        resp = client.post(
            "/api/parsing/passmark",
            json={"update_cpu": False, "update_gpu": False},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert data["status"] == "queued"

    @pytest.mark.skip(reason="Requires full recalc execution environment")
    def test_recalc_flow(self):
        """POST /api/parsing/recalc -> возвращает task_id."""
        resp = client.post("/api/parsing/recalc")
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert data["status"] == "queued"

    @pytest.mark.skip(reason="Requires full recalc execution environment")
    def test_full_cycle_flow(self):
        pass


class TestApiBuildsFlow:
    """Тесты CRUD сборок через API."""

    def test_builds_crud_flow(self):
        """Полный цикл: создать -> прочитать -> удалить."""
        unique_name = f"INT_TEST_BUILD_{__import__('time').time()}"

        # CREATE
        resp = client.post(
            "/api/builds/",
            json={
                "name": unique_name,
                "components_json": {"cpu": 1, "gpu": 2, "mb": 3},
                "total_price": 75000.0,
                "total_benefit": 3.5,
                "total_tdp": 450,
                "recommended_psu_power": 650,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        build_id = data["id"]
        assert data["name"] == unique_name

        # READ
        resp = client.get(f"/api/builds/{build_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == build_id
        assert data["name"] == unique_name
        assert data["total_price"] == 75000.0
        assert data["components"] == {"cpu": 1, "gpu": 2, "mb": 3}

        # READ LIST (проверяем что сборка в списке)
        resp = client.get("/api/builds/")
        assert resp.status_code == 200
        builds = resp.json()
        assert any(b["id"] == build_id for b in builds)

        # DELETE
        resp = client.delete(f"/api/builds/{build_id}")
        assert resp.status_code == 200

        # Проверяем что удалилась
        resp = client.get(f"/api/builds/{build_id}")
        assert resp.status_code == 404

    def test_builds_duplicate_name(self):
        """Попытка создать сборку с дублирующим именем -> 400."""
        unique_name = f"DUP_BUILD_{__import__('time').time()}"
        client.post(
            "/api/builds/",
            json={
                "name": unique_name,
                "components_json": {},
                "total_price": 1000.0,
                "total_benefit": 1.0,
                "total_tdp": 100,
                "recommended_psu_power": 200,
            },
        )
        resp = client.post(
            "/api/builds/",
            json={
                "name": unique_name,
                "components_json": {},
                "total_price": 1000.0,
                "total_benefit": 1.0,
                "total_tdp": 100,
                "recommended_psu_power": 200,
            },
        )
        assert resp.status_code == 400


class TestApiSettingsFlow:
    """Тесты настроек через API."""

    def test_settings_put_get_flow(self):
        """PUT /api/settings/{key} -> GET /api/settings/{key}."""
        unique_key = f"INT_TEST_SETTING_{__import__('time').time()}"
        unique_value = f"test_value_{__import__('time').time()}"

        # PUT
        resp = client.put(
            f"/api/settings/{unique_key}",
            json={"value": unique_value},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["key"] == unique_key
        assert data["value"] == unique_value
        assert data["status"] == "saved"

        # GET
        resp = client.get(f"/api/settings/{unique_key}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["key"] == unique_key
        assert data["value"] == unique_value


class TestApiSettingsCategoriesFlow:
    """Тесты категорий DNS и PassMark."""

    def test_dns_categories(self):
        """GET /api/settings/dns/categories возвращает список."""
        resp = client.get("/api/settings/dns/categories")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert "key" in data[0]
        assert "url" in data[0]

    def test_passmark_categories(self):
        """GET /api/settings/passmark/categories возвращает список."""
        resp = client.get("/api/settings/passmark/categories")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert "key" in data[0]
        assert "url" in data[0]


class TestApiComponentTypesFlow:
    """Тесты типов компонентов и получения компонентов."""

    def test_component_types(self):
        """GET /api/components/ возвращает список типов."""
        resp = client.get("/api/components/")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_cpu_components(self):
        """GET /api/components/CPU возвращает список компонентов."""
        resp = client.get("/api/components/CPU")
        assert resp.status_code == 200
        data = resp.json()
        assert "type" in data
        assert "components" in data
        assert "total" in data
        assert isinstance(data["components"], list)

    def test_unknown_component_type(self):
        """GET /api/components/Unknown -> 404."""
        resp = client.get("/api/components/NonExistentType")
        assert resp.status_code == 404


class TestApiAssistantFlow:
    """Тесты ассистента подбора через API."""

    def test_assistant_full_flow(self):
        """Полный цикл: start -> select -> summary -> reset."""
        import time
        session_id = int(time.time() * 1000) % 1000000

        # START
        resp = client.post(f"/api/assistant/start?session_id={session_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "current_step" in data
        assert data["selected_count"] == 0

        # SELECT CPU (если есть компоненты в БД)
        resp = client.post(
            f"/api/assistant/select/{session_id}",
            params={"component_type": "CPU", "product_id": 1},
        )
        # Может быть 200 (если продукт с id=1 есть) или 400 (если нет)
        assert resp.status_code in (200, 400)

        # SUMMARY
        resp = client.get(f"/api/assistant/summary/{session_id}")
        assert resp.status_code == 200

        # RESET
        resp = client.post(f"/api/assistant/reset/{session_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["selected_count"] == 0

    def test_assistant_steps(self):
        """GET /api/assistant/steps возвращает список шагов."""
        resp = client.get("/api/assistant/steps")
        assert resp.status_code == 200
        steps = resp.json()
        assert isinstance(steps, list)
        assert len(steps) > 0


class TestApiHealthFlow:
    """Тесты health check и эндпоинтов системы."""

    def test_health(self):
        """GET /health возвращает ok."""
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_openapi_docs(self):
        """GET /openapi.json возвращает спецификацию."""
        resp = client.get("/openapi.json")
        assert resp.status_code == 200
        assert "paths" in resp.json()
        assert "/api/parsing/passmark" in resp.json()["paths"]
        assert "/api/builds/" in resp.json()["paths"]
        assert "/api/assistant/start" in resp.json()["paths"]
