#!/usr/bin/env python3
"""
Скрипт автоматического бэкапа базы данных SQLite.
Создаёт копию БД с временной меткой, хранит последние 3 бэкапа.
"""

import argparse
import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path


def vacuum_database(db_path: str) -> bool:
    """Run VACUUM on the SQLite database to reclaim space."""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("VACUUM")
        conn.commit()
        return True
    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при выполнении VACUUM: {e}")
        return False
    finally:
        conn.close()


# Конфигурация
DB_PATH = Path(__file__).parent.parent.parent / "dnsight.db"
BACKUP_DIR = Path(__file__).parent.parent.parent / "backups"
MAX_BACKUPS = 3
LOG_FILE = Path(__file__).parent.parent.parent / "logs" / "backup.log"

# Настройка логирования
LOG_FILE.parent.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


def check_db_integrity(db_path: Path) -> bool:
    """Проверка целостности базы данных через PRAGMA integrity_check."""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()
        conn.close()
        if result and result[0] == "ok":
            logger.info("Проверка целостности БД: OK")
            return True
        else:
            logger.error(f"Проверка целостности БД провалена: {result}")
            return False
    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при проверке целостности БД: {e}")
        return False


def get_existing_backups() -> list[Path]:
    """Получить список существующих бэкапов, отсортированных по времени (новые первые).

    Сортируем по имени файла (содержит timestamp), так как shutil.copy2 сохраняет mtime исходного файла.
    """
    backups = list(BACKUP_DIR.glob("dnsight_*.db"))

    # Извлекаем timestamp из имени файла для сортировки
    def extract_timestamp(path: Path) -> str:
        # Формат: dnsight_YYYYMMDD_HHMMSS_mmmmmm.db или dnsight_YYYYMMDD_HHMMSS_mmmmmm_N.db
        name = path.stem  # убираем .db
        parts = name.split("_")
        if len(parts) >= 3:
            # Возвращаем YYYYMMDD_HHMMSS_mmmmmm для сортировки
            return "_".join(parts[1:4]) if len(parts) >= 4 else "_".join(parts[1:3])
        return name

    backups.sort(key=extract_timestamp, reverse=True)
    return backups


def rotate_backups():
    """Удалить старые бэкапы, оставив только MAX_BACKUPS последних."""
    backups = get_existing_backups()
    if len(backups) > MAX_BACKUPS:
        for old_backup in backups[MAX_BACKUPS:]:
            try:
                old_backup.unlink()
                logger.info(f"Удалён старый бэкап: {old_backup.name}")
            except Exception as e:  # noqa: BLE001
                logger.error(f"Ошибка при удалении бэкапа {old_backup.name}: {e}")


def create_backup(vacuum_after: bool = False) -> bool:
    """Создать бэкап базы данных.

    Args:
        vacuum_after: Выполнить VACUUM после бэкапа и ротации
    """
    if not DB_PATH.exists():
        logger.error(f"Файл БД не найден: {DB_PATH}")
        return False

    # Проверка целостности перед бэкапом
    if not check_db_integrity(DB_PATH):
        logger.warning("Бэкап не создан из-за ошибки целостности БД")
        return False

    # Создание имени файла с timestamp (включая микросекунды для уникальности)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_name = f"dnsight_{timestamp}.db"
    backup_path = BACKUP_DIR / backup_name

    # Дополнительная защита: если файл уже существует (маловероятно, но возможно),
    # добавляем счётчик
    counter = 0
    while backup_path.exists():
        counter += 1
        backup_name = f"dnsight_{timestamp}_{counter}.db"
        backup_path = BACKUP_DIR / backup_name

    try:
        # Копирование файла
        shutil.copy2(DB_PATH, backup_path)
        size_mb = backup_path.stat().st_size / (1024 * 1024)
        logger.info(f"Бэкап создан: {backup_name} ({size_mb:.2f} MB)")

        # Ротация старых бэкапов
        rotate_backups()

        # VACUUM после ротации (если включено)
        if vacuum_after:
            vacuum_database(DB_PATH)

        return True
    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при создании бэкапа: {e}")
        return False


def safe_create_backup(text_callback=None, vacuum_after: bool = False) -> bool:
    """Безопасное создание бэкапа с единообразной обработкой ошибок.

    Args:
        text_callback: Опциональная функция для вывода статуса (например, st.empty().text)
        vacuum_after: Выполнить VACUUM после бэкапа и ротации

    Returns:
        True если бэкап создан успешно, False при ошибке
    """
    try:
        success = create_backup(vacuum_after=vacuum_after)
        if success:
            msg = "📦 Бэкап БД создан"
            logger.info(msg)
            if text_callback:
                text_callback(msg)
        else:
            msg = "⚠️ Бэкап не создан (см. логи)"
            logger.warning(msg)
            if text_callback:
                text_callback(msg)
        return success
    except Exception as e:  # noqa: BLE001
        msg = f"⚠️ Ошибка бэкапа: {e}"
        logger.error(msg)
        if text_callback:
            text_callback(msg)
        return False


def main():
    """Точка входа для запуска из командной строки или планировщика."""
    parser = argparse.ArgumentParser(description="Скрипт бэкапа базы данных DNSight")
    parser.add_argument(
        "--vacuum",
        action="store_true",
        help="Выполнить VACUUM после бэкапа для освобождения места",
    )
    args = parser.parse_args()

    logger.info("=" * 50)
    logger.info("Запуск бэкапа базы данных")
    logger.info("=" * 50)

    BACKUP_DIR.mkdir(exist_ok=True)

    success = create_backup(vacuum_after=args.vacuum)

    if success:
        logger.info("Бэкап завершён успешно")
    else:
        logger.error("Бэкап завершён с ошибкой")

    logger.info("=" * 50)


if __name__ == "__main__":
    main()
