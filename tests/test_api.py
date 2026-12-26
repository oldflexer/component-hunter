"""Тесты для FastAPI API (заменяют старые E2E Streamlit тесты)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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