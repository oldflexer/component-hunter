"""Тесты на утечки памяти фронтенда и бэкенда.

Проверяют, что потребление памяти не растёт бесконечно
при многократных запросах к API и загрузке HTML страниц.
"""

import os
import psutil
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def process():
    return psutil.Process(os.getpid())


@pytest.mark.memory
def test_memory_stability_api_requests(client, process):
    """Проверка отсутствия утечки памяти при множественных API запросах."""
    # Измеряем начальное потребление памяти
    initial_memory = process.memory_info().rss

    # Делаем 100 запросов к различным эндпоинтам
    endpoints = [
        "/health",
        "/api/diagnostics/",
        "/api/components/",
        "/api/components/CPU?limit=10",
        "/api/analytics/",
        "/api/settings/",
        "/api/builds/",
        "/api/change-log/",
        "/api/heatmaps/",
        "/api/product-status/",
    ]

    for i in range(100):
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code in (200, 404)

    # Измеряем память после запросов
    final_memory = process.memory_info().rss
    memory_growth = final_memory - initial_memory

    # Память не должна расти более чем на 50 МБ (допустимый порог)
    # Это грубая проверка - реальная утечка будет расти линейно
    assert memory_growth < 50 * 1024 * 1024, (
        f"Подозрительный рост памяти: {memory_growth / 1024 / 1024:.1f} МБ"
    )


@pytest.mark.memory
def test_memory_stability_html_pages(client, process):
    """Проверка отсутствия утечки памяти при загрузке HTML страниц."""
    initial_memory = process.memory_info().rss

    pages = [
        "/frontend/",
        "/frontend/components",
        "/frontend/summary",
        "/frontend/analytics",
        "/frontend/builds",
        "/frontend/assistant",
        "/frontend/parsing",
        "/frontend/settings",
    ]

    for i in range(50):
        for page in pages:
            response = client.get(page)
            assert response.status_code != 500

    final_memory = process.memory_info().rss
    memory_growth = final_memory - initial_memory

    assert memory_growth < 50 * 1024 * 1024, (
        f"Подозрительный рост памяти при загрузке страниц: {memory_growth / 1024 / 1024:.1f} МБ"
    )