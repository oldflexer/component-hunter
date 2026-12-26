"""Нагрузочное тестирование API.

Проверяет производительность API под нагрузкой: время отклика,
производительность при множественных последовательных запросах.
"""

import time
import statistics
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.load
def test_api_response_time(client):
    """Проверка среднего времени отклика API эндпоинтов."""
    endpoints = [
        "/health",
        "/api/diagnostics/",
        "/api/components/",
        "/api/components/CPU?limit=10",
        "/api/analytics/",
        "/api/settings/",
    ]

    times = []
    for endpoint in endpoints:
        for _ in range(10):
            start = time.perf_counter()
            response = client.get(endpoint)
            elapsed = time.perf_counter() - start
            times.append(elapsed)
            assert response.status_code in (200, 404)

    avg_time = statistics.mean(times)
    max_time = max(times)

    # Среднее время отклика не должно превышать 500 мс
    assert avg_time < 0.5, f"Среднее время отклика слишком высокое: {avg_time:.3f} с"
    # Максимальное время не должно превышать 2 секунды
    assert max_time < 2.0, f"Максимальное время отклика слишком высокое: {max_time:.3f} с"


@pytest.mark.load
def test_concurrent_requests_simulation(client):
    """Симуляция одновременных запросов (последовательно)."""
    endpoint = "/api/components/CPU?limit=5"
    times = []

    for _ in range(50):
        start = time.perf_counter()
        response = client.get(endpoint)
        elapsed = time.perf_counter() - start
        times.append(elapsed)
        assert response.status_code == 200

    avg_time = statistics.mean(times)
    p95 = sorted(times)[int(len(times) * 0.95)]

    assert avg_time < 0.5, f"Среднее время отклика: {avg_time:.3f} с"
    assert p95 < 1.0, f"95-й перцентиль времени отклика: {p95:.3f} с"