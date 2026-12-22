"""E2E-тесты Streamlit-приложения (Эпик 11.4).

Проверяют, что приложение запускается без исключений,
корректно рендерит ключевые страницы и навигацию.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).parent.parent / "app.py")
APP_TIMEOUT = 120

# Страницы, которые должны рендериться без исключений
KEY_PAGES = [
    "Сводка",
    "Таблицы",
    "Диагностика",
    "Формы",
    "Графики",
    "Аналитика",
    "Запросы",
    "Подбор компонентов",
    "Тепловые карты",
    "ПК-подбор",
    "Ассистент сборки",
    "Настройки",
    "Статус товаров",
    "История изменений",
]

SIDEBAR_BUTTONS = [
    "Сводка",
    "Таблицы",
    "Настройки",
    "История изменений",
    "ПК-подбор",
    "Ассистент сборки",
]


@pytest.mark.slow
def test_app_runs_without_exception():
    """Приложение запускается без исключений."""
    at = AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT)
    at.run()
    assert not at.exception


@pytest.mark.slow
def test_app_renders_sidebar_navigation():
    """В сайдбаре есть кнопки основных разделов."""
    at = AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT)
    at.run()
    assert not at.exception
    labels = [b.label for b in at.button]
    for expected in SIDEBAR_BUTTONS:
        assert expected in labels, f"Кнопка '{expected}' не найдена в сайдбаре"


@pytest.mark.slow
@pytest.mark.parametrize("page_name", KEY_PAGES)
def test_key_pages_render_without_exception(page_name):
    """Каждая ключевая страница рендерится без исключений."""
    at = AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT)
    at.run()
    assert not at.exception

    # Нажимаем кнопку страницы в сайдбаре
    found = False
    for btn in at.button:
        if btn.label == page_name:
            btn.click()
            found = True
            break
    assert found, f"Кнопка '{page_name}' не найдена в сайдбаре"

    at.run()
    assert not at.exception, f"Страница '{page_name}' вызвала исключение"


@pytest.mark.slow
def test_change_log_page_renders():
    """Страница 'История изменений' отображается корректно."""
    at = AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT)
    at.run()
    assert not at.exception

    # Переходим на страницу истории изменений
    for btn in at.button:
        if btn.label == "История изменений":
            btn.click()
            break
    at.run()
    assert not at.exception

    # Проверяем, что есть заголовок или таблица
    assert at.markdown or at.dataframe or at.table


@pytest.mark.slow
def test_builds_page_renders():
    """Страница 'ПК-подбор' отображается корректно."""
    at = AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT)
    at.run()
    assert not at.exception

    for btn in at.button:
        if btn.label == "ПК-подбор":
            btn.click()
            break
    at.run()
    assert not at.exception

    assert at.markdown or at.dataframe or at.table


@pytest.mark.slow
def test_build_assistant_page_renders():
    """Страница 'Ассистент сборки' отображается корректно."""
    at = AppTest.from_file(APP_PATH, default_timeout=APP_TIMEOUT)
    at.run()
    assert not at.exception

    for btn in at.button:
        if btn.label == "Ассистент сборки":
            btn.click()
            break
    at.run()
    assert not at.exception

    assert at.markdown or at.dataframe or at.table