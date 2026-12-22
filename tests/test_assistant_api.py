"""Тесты для API ассистента подбора ПК (app/api/assistant.py)."""

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture
def session_id():
    """Уникальный session_id для каждого теста."""
    import time
    return int(time.time() * 1000) % 1000000


@patch("dnsight.workers.update_passmark.update_passmark_scores")
def test_start_assistant_build(mock_passmark, session_id):
    """Создание новой сборки через POST /api/assistant/start."""
    resp = client.post(f"/api/assistant/start?session_id={session_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_step" in data
    assert "selected_components" in data
    assert "selected_count" in data
    assert "is_complete" in data
    assert "total_price" in data
    assert "total_tdp" in data
    assert data["selected_count"] == 0
    assert data["is_complete"] is False


def test_start_assistant_build_with_first_type(session_id):
    """Создание сборки с первым типом компонента."""
    resp = client.post(f"/api/assistant/start?session_id={session_id}&first_component_type=CPU")
    assert resp.status_code == 200
    data = resp.json()
    assert data["current_step"] == "CPU"


def test_get_state(session_id):
    """Получение состояния сборки через GET /api/assistant/state/{session_id}."""
    # Сначала создаём сборку
    client.post(f"/api/assistant/start?session_id={session_id}")
    resp = client.get(f"/api/assistant/state/{session_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_step" in data
    assert "selected_components" in data


def test_get_state_nonexistent_session():
    """Получение состояния несуществующей сессии."""
    resp = client.get("/api/assistant/state/999999999")
    assert resp.status_code == 200  # Создаёт новую пустую сессию


@patch("dnsight.workers.update_passmark.update_passmark_scores")
def test_select_component(mock_passmark, session_id):
    """Выбор компонента через POST /api/assistant/select/{session_id}."""
    client.post(f"/api/assistant/start?session_id={session_id}")
    resp = client.post(
        f"/api/assistant/select/{session_id}",
        params={"component_type": "CPU", "product_id": 1},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["selected_count"] == 1


def test_select_component_invalid_type(session_id):
    """Выбор компонента с некорректным типом."""
    client.post(f"/api/assistant/start?session_id={session_id}")
    resp = client.post(
        f"/api/assistant/select/{session_id}",
        params={"component_type": "INVALID", "product_id": 1},
    )
    assert resp.status_code == 400


@patch("dnsight.workers.update_passmark.update_passmark_scores")
def test_deselect_component(mock_passmark, session_id):
    """Удаление компонента через POST /api/assistant/deselect/{session_id}."""
    client.post(f"/api/assistant/start?session_id={session_id}")
    client.post(
        f"/api/assistant/select/{session_id}",
        params={"component_type": "CPU", "product_id": 1},
    )
    resp = client.post(
        f"/api/assistant/deselect/{session_id}",
        params={"component_type": "CPU"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["selected_count"] == 0


@patch("dnsight.workers.update_passmark.update_passmark_scores")
def test_reset_build(mock_passmark, session_id):
    """Сброс сборки через POST /api/assistant/reset/{session_id}."""
    client.post(f"/api/assistant/start?session_id={session_id}")
    client.post(
        f"/api/assistant/select/{session_id}",
        json={"component_type": "CPU", "product_id": 1},
    )
    resp = client.post(f"/api/assistant/reset/{session_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["selected_count"] == 0


def test_get_options(session_id):
    """Получение вариантов компонента через GET /api/assistant/options/{session_id}/{component_type}."""
    client.post(f"/api/assistant/start?session_id={session_id}")
    resp = client.get(f"/api/assistant/options/{session_id}/CPU")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_build_summary(session_id):
    """Получение сводки сборки через GET /api/assistant/summary/{session_id}."""
    client.post(f"/api/assistant/start?session_id={session_id}")
    resp = client.get(f"/api/assistant/summary/{session_id}")
    assert resp.status_code == 200


def test_get_steps():
    """Получение рекомендуемых шагов через GET /api/assistant/steps."""
    resp = client.get("/api/assistant/steps")
    assert resp.status_code == 200
    steps = resp.json()
    assert isinstance(steps, list)
    assert len(steps) > 0
