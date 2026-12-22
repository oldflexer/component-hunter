import logging
import os
import sys
from logging.handlers import RotatingFileHandler


def setup_logging(level=logging.INFO, log_file: str | None = None, mode="a",
                  max_bytes: int = 10 * 1024 * 1024, backup_count: int = 5):
    """Настройка корневого логгера для всего приложения с ротацией логов.

    Args:
        level: Уровень логирования (по умолчанию INFO).
        log_file: Путь к файлу для записи логов (опционально).
        mode: Режим открытия файла логов (по умолчанию 'a').
        max_bytes: Максимальный размер файла лога в байтах перед ротацией
            (по умолчанию 10 МБ).
        backup_count: Количество резервных файлов для хранения
            (по умолчанию 5).
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file,
            mode=mode,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)


def get_logger(name: str, log_file: str | None = None, level=logging.INFO,
               mode="a", max_bytes: int = 10 * 1024 * 1024,
               backup_count: int = 5):
    """Создать и настроить логгер с заданным именем и ротацией логов.

    Args:
        name: Имя логгера (обычно __name__ модуля).
        log_file: Путь к файлу для записи логов (опционально).
        level: Уровень логирования (по умолчанию INFO).
        mode: Режим открытия файла логов (по умолчанию 'a').
        max_bytes: Максимальный размер файла лога в байтах перед ротацией
            (по умолчанию 10 МБ).
        backup_count: Количество резервных файлов для хранения
            (по умолчанию 5).

    Returns:
        Настроенный экземпляр logging.Logger.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file,
            mode=mode,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
