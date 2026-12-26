"""E2E smoke-тесты Streamlit-приложения (Эпик 11.4).

Проверяют, что приложение запускается без исключений и рендерит основные элементы.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).parent.parent / "app.py")


@pytest.mark.slow
def test_app_runs_without_exception():
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception


@pytest.mark.slow
def test_app_renders_sidebar_navigation():
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception
    # В сайдбаре должны быть кнопки разделов
    labels = [b.label for b in at.button]
    for expected in ["Сводка", "Таблицы", "Настройки"]:
        assert expected in labels
