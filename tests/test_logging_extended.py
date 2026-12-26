"""
Тесты для dnsight/core/logging.py
"""

import logging
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.core.logging import get_logger, setup_logging


def _close_logger_handlers(logger):
    """Закрывает все хендлеры логгера для освобождения файлов."""
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)


class TestSetupLogging:
    """Тесты для setup_logging."""

    def test_setup_logging_default_level(self):
        """Настройка логирования с уровнем по умолчанию."""
        root_logger = logging.getLogger()
        _close_logger_handlers(root_logger)
        setup_logging(level=logging.INFO)
        assert root_logger.level == logging.INFO
        assert len(root_logger.handlers) == 1  # console handler
        _close_logger_handlers(root_logger)

    def test_setup_logging_with_file(self):
        """Настройка логирования с файлом."""
        root_logger = logging.getLogger()
        _close_logger_handlers(root_logger)
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "test.log")
            setup_logging(level=logging.DEBUG, log_file=log_file)
            assert root_logger.level == logging.DEBUG
            assert len(root_logger.handlers) == 2  # console + file
            assert os.path.exists(log_file)
            _close_logger_handlers(root_logger)

    def test_setup_logging_clears_existing_handlers(self):
        """Настройка логирования очищает существующие хендлеры."""
        root_logger = logging.getLogger()
        # Добавляем фиктивный хендлер
        dummy_handler = logging.StreamHandler()
        root_logger.addHandler(dummy_handler)
        assert len(root_logger.handlers) >= 1
        setup_logging(level=logging.INFO)
        # Хендлеры должны быть очищены и добавлены новые
        assert dummy_handler not in root_logger.handlers
        _close_logger_handlers(root_logger)


class TestGetLogger:
    """Тесты для get_logger."""

    def test_get_logger_returns_logger(self):
        """Возвращает экземпляр logging.Logger."""
        logger = get_logger("test_logger")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_logger"
        _close_logger_handlers(logger)

    def test_get_logger_with_file(self):
        """Создаёт логгер с файлом."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "test_logger.log")
            logger = get_logger("test_logger_file", log_file=log_file)
            assert isinstance(logger, logging.Logger)
            assert len(logger.handlers) == 2  # console + file
            assert os.path.exists(log_file)
            _close_logger_handlers(logger)

    def test_get_logger_custom_level(self):
        """Создаёт логгер с кастомным уровнем."""
        logger = get_logger("test_logger_level", level=logging.DEBUG)
        assert logger.level == logging.DEBUG
        _close_logger_handlers(logger)

    def test_get_logger_clears_existing_handlers(self):
        """Очищает существующие хендлеры при повторном создании."""
        logger = get_logger("test_logger_clear")
        # Добавляем фиктивный хендлер
        dummy_handler = logging.StreamHandler()
        logger.addHandler(dummy_handler)
        assert len(logger.handlers) >= 2
        # Повторное создание должно очистить хендлеры
        logger2 = get_logger("test_logger_clear")
        assert dummy_handler not in logger2.handlers
        assert len(logger2.handlers) == 1  # только console handler
        _close_logger_handlers(logger2)

    def test_get_logger_mode_append(self):
        """Режим открытия файла 'a' (дозапись)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "test_mode.log")
            # Создаём файл с начальным содержимым
            with open(log_file, "w") as f:
                f.write("initial content\n")
            logger = get_logger("test_logger_mode", log_file=log_file, mode="a")
            assert isinstance(logger, logging.Logger)
            assert os.path.exists(log_file)
            _close_logger_handlers(logger)
