"""Тесты для модуля логирования с ротацией (dnsight/core/logging.py)."""

import logging
import os
import tempfile
from logging.handlers import RotatingFileHandler

import pytest

from dnsight.core.logging import get_logger, setup_logging


@pytest.fixture
def temp_log_file():
    """Создаёт временный путь к файлу лога и закрывает обработчики после теста."""
    fd, path = tempfile.mkstemp(suffix=".log")
    os.close(fd)
    os.unlink(path)
    yield path
    # Закрываем все обработчики всех логгеров, чтобы освободить файлы на Windows
    for logger in logging.Logger.manager.loggerDict.values():
        if isinstance(logger, logging.Logger):
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        handler.close()
        root_logger.removeHandler(handler)
    if os.path.exists(path):
        os.unlink(path)


class TestLoggingRotation:
    """Тесты ротации логов."""

    def test_get_logger_creates_rotating_handler(self, temp_log_file):
        """get_logger с log_file создаёт RotatingFileHandler."""
        logger = get_logger("test_rotation", log_file=temp_log_file)

        handlers = logger.handlers
        file_handlers = [h for h in handlers if isinstance(h, RotatingFileHandler)]
        assert len(file_handlers) == 1
        assert file_handlers[0].maxBytes == 10 * 1024 * 1024  # 10 МБ по умолчанию
        assert file_handlers[0].backupCount == 5  # 5 резервных копий по умолчанию

    def test_setup_logging_creates_rotating_handler(self, temp_log_file):
        """setup_logging с log_file создаёт RotatingFileHandler."""
        setup_logging(log_file=temp_log_file)

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        assert len(file_handlers) == 1
        assert file_handlers[0].maxBytes == 10 * 1024 * 1024
        assert file_handlers[0].backupCount == 5

    def test_custom_max_bytes_and_backup_count(self, temp_log_file):
        """Можно задать кастомные max_bytes и backup_count."""
        logger = get_logger(
            "test_custom",
            log_file=temp_log_file,
            max_bytes=1024,
            backup_count=3,
        )

        file_handlers = [
            h for h in logger.handlers if isinstance(h, RotatingFileHandler)
        ]
        assert len(file_handlers) == 1
        assert file_handlers[0].maxBytes == 1024
        assert file_handlers[0].backupCount == 3

    def test_logger_writes_to_file(self, temp_log_file):
        """Логгер пишет сообщения в файл."""
        logger = get_logger("test_writes", log_file=temp_log_file)

        logger.info("Test log message")

        # Force flush
        for handler in logger.handlers:
            handler.flush()

        assert os.path.exists(temp_log_file)
        with open(temp_log_file, encoding="utf-8") as f:
            content = f.read()
        assert "Test log message" in content

    def test_logger_no_file_handler_when_log_file_none(self):
        """Когда log_file=None, файловый обработчик не создаётся."""
        logger = get_logger("test_no_file", log_file=None)
        file_handlers = [
            h for h in logger.handlers if isinstance(h, RotatingFileHandler)
        ]
        assert len(file_handlers) == 0
