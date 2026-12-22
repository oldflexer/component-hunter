"""Тесты для FastAPI API (заменяют старые E2E Streamlit тесты)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import socket
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _redis_available():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        s.connect(("localhost", 6379))
        s.close()
        return True
    except Exception:
        return False


_needs_redis = pytest.mark.skipif(
    not _redis_available(),
    reason="Requires Redis server for Celery backend",
)


def test_health():
    """Проверка эндпоинта здоровья."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_root():
    """Проверка корневого эндпоинта — отдаёт HTML фронтенда."""
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers.get("content-type", "")
    assert "Component Hunter" in resp.text


def test_list_component_types():
    """Получение списка типов компонентов."""
    resp = client.get("/api/components/")
    assert resp.status_code == 200
    types = resp.json()
    assert len(types) > 0
    assert any(t["name"] == "CPU" for t in types)


def test_get_cpu_components():
    """Получение компонентов CPU."""
    resp = client.get("/api/components/CPU")
    assert resp.status_code == 200
    data = resp.json()
    # Новый формат: {"components": [...], "total": N}
    assert isinstance(data, dict)
    assert "components" in data
    assert "total" in data
    assert isinstance(data["components"], list)


def test_get_unknown_component_type():
    """Попытка получить неизвестный тип компонента."""
    resp = client.get("/api/components/UnknownType")
    assert resp.status_code == 404


def test_list_builds():
    """Получение списка сборок."""
    resp = client.get("/api/builds/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_tables():
    """Получение списка таблиц БД."""
    resp = client.get("/api/tables/")
    assert resp.status_code == 200
    tables = resp.json()
    assert "products" in tables
    assert "models" in tables


def test_get_change_log():
    """Получение аудит-лога."""
    resp = client.get("/api/change-log/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_settings():
    """Получение настроек."""
    resp = client.get("/api/settings/")
    assert resp.status_code == 200
    data = resp.json()
    assert "dns_selected_categories" in data


def test_openapi_docs():
    """Проверка доступности OpenAPI документации."""
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    assert "paths" in resp.json()


# --- POST/PUT/DELETE coverage per PLAN.md §6 backlog ---

def test_create_build():
    """Создание новой сборки через POST /api/builds/."""
    resp = client.post(
        "/api/builds/",
        json={
            "name": f"Test Build API {__import__('time').time()}",
            "components_json": {"cpu": 1, "gpu": 2},
            "total_price": 50000.0,
            "total_benefit": 1.5,
            "total_tdp": 300,
            "recommended_psu_power": 500,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"].startswith("Test Build API")
    assert "id" in data


def test_create_build_duplicate_name():
    """Попытка создать сборку с существующим именем — 400."""
    unique_name = f"Dup Build {__import__('time').time()}"
    client.post(
        "/api/builds/",
        json={
            "name": unique_name,
            "components_json": {},
            "total_price": 0.0,
            "total_benefit": 0.0,
            "total_tdp": 0,
            "recommended_psu_power": 0,
        },
    )
    resp = client.post(
        "/api/builds/",
        json={
            "name": unique_name,
            "components_json": {},
            "total_price": 0.0,
            "total_benefit": 0.0,
            "total_tdp": 0,
            "recommended_psu_power": 0,
        },
    )
    assert resp.status_code == 400


def test_get_and_delete_build():
    """Получение и удаление сборки через GET/DELETE /api/builds/{id}."""
    # Сначала создаём
    create_resp = client.post(
        "/api/builds/",
        json={
            "name": "Temp Build",
            "components_json": {},
            "total_price": 1000.0,
            "total_benefit": 0.5,
            "total_tdp": 100,
            "recommended_psu_power": 200,
        },
    )
    assert create_resp.status_code == 200
    build_id = create_resp.json()["id"]

    # Получаем
    get_resp = client.get(f"/api/builds/{build_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == build_id

    # Удаляем
    delete_resp = client.delete(f"/api/builds/{build_id}")
    assert delete_resp.status_code == 200

    # Проверяем что удалилось
    get_resp2 = client.get(f"/api/builds/{build_id}")
    assert get_resp2.status_code == 404


def test_delete_nonexistent_build():
    """Удаление несуществующей сборки — 404."""
    resp = client.delete("/api/builds/999999")
    assert resp.status_code == 404


def test_update_setting():
    """Обновление настройки через PUT /api/settings/{key}."""
    resp = client.put("/api/settings/test_api_key", json={"value": "test_value_123"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["key"] == "test_api_key"
    assert data["value"] == "test_value_123"
    assert data["status"] == "saved"


def test_get_updated_setting():
    """Получение обновлённой настройки."""
    resp = client.get("/api/settings/test_api_key")
    assert resp.status_code == 200
    data = resp.json()
    assert data["key"] == "test_api_key"
    assert data["value"] == "test_value_123"


def test_start_dns_parsing():
    """Запуск DNS парсинга — возвращает task_id."""
    resp = client.post(
        "/api/parsing/dns",
        json={"categories": []},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "task_id" in data
    assert data["status"] == "queued"


from unittest.mock import patch


@_needs_redis
def test_start_passmark():
    """Запуск PassMark обновления — возвращает task_id."""
    with patch("app.api.parsing.update_passmark_scores", create=True):
        resp = client.post(
            "/api/parsing/passmark",
            json={"update_cpu": False, "update_gpu": False},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert data["status"] == "queued"


@_needs_redis
def test_start_recalc():
    """Запуск пересчёта скоров — возвращает task_id."""
    with patch("app.api.parsing.recalculate_scores", create=True):
        resp = client.post("/api/parsing/recalc")
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert data["status"] == "queued"


def test_start_assistant_build():
    """Запуск ассистента сборки — возвращает состояние."""
    resp = client.post("/api/assistant/start?session_id=99999")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_step" in data
    assert "selected_components" in data