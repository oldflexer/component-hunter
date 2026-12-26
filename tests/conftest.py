"""Конфигурация pytest: подавление лог-шума и общие фикстуры."""

import logging

import pytest

# Подавляем INFO-логи от saver/recalc/parsers во время тестов
for logger_name in [
    "saver",
    "recalc",
    "passmark",
    "dns",
    "dashboard",
    "benefit",
]:
    logging.getLogger(logger_name).setLevel(logging.WARNING)

# Подавляем SAWarning от SQLAlchemy в тестах
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=".*Coercing Subquery object.*")
