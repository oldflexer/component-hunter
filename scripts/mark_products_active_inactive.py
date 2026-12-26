#!/usr/bin/env python3
"""
Скрипт для активации и деактивации компонентов в БД.

Режимы:
  --activate-all      Установить is_active=True для всех продуктов
  --deactivate-stale  Установить is_active=False для продуктов без PriceHistory за N дней
  --days              Количество дней для определения "устаревших" (по умолчанию 28)

Перед любыми изменениями создаётся специальный бэкап БД.
"""

import argparse
import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

# Добавляем корень проекта в sys.path для импорта dnsight
sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.core.database import SessionLocal, init_db
from dnsight.core.backup import safe_create_backup
from dnsight.core.models import Product, PriceHistory

# Настройка логирования
LOG_FILE = Path(__file__).parent.parent / "logs" / "product_activity.log"
LOG_FILE.parent.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def create_safety_backup() -> bool:
    """Создать специальный бэкап БД перед изменениями."""
    logger.info("=" * 60)
    logger.info("Создание специального бэкапа БД перед изменениями...")
    logger.info("=" * 60)
    return safe_create_backup()


def print_report(db, label: str):
    """Вывести статистику активных/неактивных продуктов."""
    total = db.query(Product).count()
    active = db.query(Product).filter(Product.is_active == True).count()
    inactive = db.query(Product).filter(Product.is_active == False).count()
    logger.info(f"--- {label} ---")
    logger.info(f"Всего продуктов: {total}")
    logger.info(f"Активных: {active}")
    logger.info(f"Неактивных: {inactive}")


def activate_all_products(db) -> int:
    """Установить is_active=True для всех продуктов. Вернуть количество изменённых."""
    products = db.query(Product).filter(Product.is_active == False).all()
    count = len(products)
    for product in products:
        product.is_active = True
        logger.info(f"Активирован: {product.name} (ID: {product.id})")
    if count > 0:
        db.commit()
        logger.info(f"Всего активировано: {count}")
    return count


def deactivate_stale_products(db, days: int) -> int:
    """Установить is_active=False для продуктов без PriceHistory за days дней.
    
    Продукт считается устаревшим, если у него НЕТ записей в PriceHistory
    с timestamp >= cutoff (now - days).
    """
    cutoff = datetime.now(UTC) - timedelta(days=days)
    logger.info(f"Отсечка для деактивации: последняя цена >= {cutoff}")
    
    products = (
        db.query(Product)
        .filter(Product.is_active == True)
        .filter(
            ~Product.price_history.any(PriceHistory.timestamp >= cutoff)
        )
        .all()
    )
    count = len(products)
    for product in products:
        # Получаем дату последней цены для лога
        last_price = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == product.id)
            .order_by(PriceHistory.timestamp.desc())
            .first()
        )
        last_price_str = last_price.timestamp if last_price else "никогда"
        product.is_active = False
        logger.info(
            f"Деактивирован (устарел): {product.name} (ID: {product.id}, "
            f"последняя цена: {last_price_str})"
        )
    if count > 0:
        db.commit()
        logger.info(f"Всего деактивировано: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(
        description="Активация и деактивация компонентов в БД DNSight"
    )
    parser.add_argument(
        "--activate-all",
        action="store_true",
        help="Установить is_active=True для всех продуктов",
    )
    parser.add_argument(
        "--deactivate-stale",
        action="store_true",
        help="Установить is_active=False для продуктов без PriceHistory за N дней",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=28,
        help="Количество дней для определения устаревших продуктов (по умолчанию 28)",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Пропустить создание бэкапа (не рекомендуется)",
    )
    args = parser.parse_args()

    if not args.activate_all and not args.deactivate_stale:
        parser.error("Необходимо указать --activate-all и/или --deactivate-stale")

    # Инициализация БД
    init_db()
    db = SessionLocal()

    try:
        # Отчёт до изменений
        print_report(db, "ДО изменений")

        # Создание специального бэкапа
        if not args.no_backup:
            if not create_safety_backup():
                logger.error("Не удалось создать бэкап. Прерывание.")
                sys.exit(1)
        else:
            logger.warning("Бэкап пропущен по запросу пользователя (--no-backup)")

        # Этап 1: Активация всех
        if args.activate_all:
            logger.info("=" * 60)
            logger.info("Этап 1: Активация всех продуктов")
            logger.info("=" * 60)
            activated = activate_all_products(db)
            print_report(db, "ПОСЛЕ активации всех")

        # Этап 2: Деактивация устаревших
        if args.deactivate_stale:
            logger.info("=" * 60)
            logger.info(f"Этап 2: Деактивация продуктов без PriceHistory > {args.days} дней")
            logger.info("=" * 60)
            deactivated = deactivate_stale_products(db, args.days)
            print_report(db, "ПОСЛЕ деактивации устаревших")

        # Итоговый отчёт
        logger.info("=" * 60)
        logger.info("ИТОГОВЫЙ ОТЧЁТ")
        logger.info("=" * 60)
        print_report(db, "ИТОГО")

    finally:
        db.close()


if __name__ == "__main__":
    main()