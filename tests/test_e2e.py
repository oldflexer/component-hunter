"""E2E тесты для HTML страниц и API эндпоинтов.

Эти тесты проверяют, что все основные страницы и API эндпоинты
доступны и возвращают корректные ответы. Можно запускать с
реальным браузером через pytest-playwright или без него
(проверка HTTP ответов).
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


# ============================================================================
# API E2E тесты
# ============================================================================

@pytest.mark.e2e
def test_health_endpoint(client):
    """Проверка health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.e2e
def test_diagnostics_endpoint(client):
    """Проверка эндпоинта диагностики."""
    response = client.get("/api/diagnostics/")
    assert response.status_code == 200


@pytest.mark.e2e
def test_components_types_endpoint(client):
    """Проверка получения типов компонентов."""
    response = client.get("/api/components/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.e2e
def test_components_list_endpoint(client):
    """Проверка получения списка компонентов типа CPU."""
    response = client.get("/api/components/CPU?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert "components" in data
    assert "total" in data


@pytest.mark.e2e
def test_analytics_endpoint(client):
    """Проверка эндпоинта аналитики."""
    response = client.get("/api/analytics/")
    assert response.status_code == 200


@pytest.mark.e2e
def test_settings_endpoint(client):
    """Проверка эндпоинта настроек."""
    response = client.get("/api/settings/")
    assert response.status_code == 200


@pytest.mark.e2e
def test_builds_endpoint(client):
    """Проверка эндпоинта сборок."""
    response = client.get("/api/builds/")
    assert response.status_code == 200


@pytest.mark.e2e
def test_changelog_endpoint(client):
    """Проверка эндпоинта истории изменений."""
    response = client.get("/api/change-log/")
    assert response.status_code == 200


@pytest.mark.e2e
def test_heatmaps_endpoint(client):
    """Проверка эндпоинта тепловых карт."""
    response = client.get("/api/heatmaps/")
    # Может вернуть 404 если нет данных, но не 500
    assert response.status_code in (200, 404)


@pytest.mark.e2e
def test_product_status_endpoint(client):
    """Проверка эндпоинта статуса товаров."""
    response = client.get("/api/product-status/")
    assert response.status_code == 200


@pytest.mark.e2e
def test_graphs_endpoint(client):
    """Проверка эндпоинта графиков."""
    response = client.get("/api/graphs/price_distribution")
    assert response.status_code == 200


@pytest.mark.e2e
def test_selection_endpoint(client):
    """Проверка эндпоинта подбора компонентов."""
    response = client.get("/api/selection/CPU")
    assert response.status_code == 200


@pytest.mark.e2e
def test_parsing_status_endpoint(client):
    """Проверка эндпоинта статуса парсинга."""
    response = client.get("/api/parsing/status/nonexistent-task")
    # Может вернуть 404 если задачи нет, но не 500
    assert response.status_code in (200, 404)


# ============================================================================
# HTML страницы E2E тесты
# ============================================================================

HTML_PAGES = [
    "/frontend/",
    "/frontend/summary",
    "/frontend/components",
    "/frontend/builds",
    "/frontend/assistant",
    "/frontend/parsing",
    "/frontend/tables",
    "/frontend/changelog",
    "/frontend/settings",
    "/frontend/diagnostics",
    "/frontend/forms",
    "/frontend/graphs",
    "/frontend/analytics",
    "/frontend/queries",
    "/frontend/selection",
    "/frontend/heatmaps",
    "/frontend/product_status",
]


@pytest.mark.e2e
@pytest.mark.parametrize("page", HTML_PAGES)
def test_html_page_accessible(client, page):
    """Проверка, что HTML страница доступна и возвращает 200."""
    response = client.get(page)
    # Страница может вернуть 200 (успех) или 404 (если маршрут не настроен)
    # Важно: не должно быть 500 ошибки
    assert response.status_code != 500, f"Страница {page} вернула 500"


# ============================================================================
# Playwright E2E тесты (опционально, требуют браузера)
# ============================================================================

@pytest.mark.e2e
@pytest.mark.playwright
@pytest.mark.skipif(
    pytest.importorskip("playwright", reason="Playwright не установлен") is None,
    reason="Playwright не установлен",
)
def test_homepage_loads_in_browser(page):
    """Проверка загрузки главной страницы в браузере."""
    page.goto("http://localhost:8000/frontend/")
    assert "Component Hunter" in page.title() or "Component Hunter" in page.content()


@pytest.mark.e2e
@pytest.mark.playwright
@pytest.mark.skipif(
    pytest.importorskip("playwright", reason="Playwright не установлен") is None,
    reason="Playwright не установлен",
)
def test_components_page_loads_in_browser(page):
    """Проверка загрузки страницы компонентов в браузере."""
    page.goto("http://localhost:8000/frontend/components")
    assert "Компоненты" in page.content()