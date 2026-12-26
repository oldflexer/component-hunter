#!/usr/bin/env python3
"""
Скрипт для починки аномальных цен в PriceHistory.

Проблема: парсер склеил текущую цену и старую цену (со скидкой) в одно число.
Например: "32 999 ₽" + "40 999" -> 3299940999

Скрипт:
1. Находит все записи в PriceHistory с ценой > 10_000_000 руб.
2. Пытается разделить склеенную цену на текущую и старую
3. Удаляет аномальные записи или исправляет их
4. Делает бэкап БД перед изменениями
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.core.database import SessionLocal
from dnsight.core.models import PriceHistory, Product, ProductType
from sqlalchemy import func
from scripts.backup_db import safe_create_backup
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/fix_prices.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from dnsight.config.settings import ANOMALY_THRESHOLD, MAX_REASONABLE_PRICE, MIN_REASONABLE_PRICE

def find_anomalous_prices(db):
    """Находит все аномальные цены в PriceHistory."""
    return db.query(PriceHistory).filter(PriceHistory.price > ANOMALY_THRESHOLD).all()


def try_split_price(anomalous_price: float) -> tuple[float | None, float | None]:
    """
    Пытается разделить склеенную цену на текущую и старую.
    
    Логика: если цена имеет 8-10 цифр, пробуем разделить пополам.
    Например: 3299940999 -> 32999 и 40999
    """
    price_str = str(int(anomalous_price))
    
    if 8 <= len(price_str) <= 10:
        mid = len(price_str) // 2
        part1 = int(price_str[:mid])
        part2 = int(price_str[mid:])
        
        if MIN_REASONABLE_PRICE <= part1 <= MAX_REASONABLE_PRICE and MIN_REASONABLE_PRICE <= part2 <= MAX_REASONABLE_PRICE:
            current = min(part1, part2)
            old = max(part1, part2)
            return current, old
    
    if 11 <= len(price_str) <= 12:
        for split_pos in [5, 6]:
            part1 = int(price_str[:split_pos])
            part2 = int(price_str[split_pos:])
            if MIN_REASONABLE_PRICE <= part1 <= MAX_REASONABLE_PRICE and MIN_REASONABLE_PRICE <= part2 <= MAX_REASONABLE_PRICE:
                current = min(part1, part2)
                old = max(part1, part2)
                return current, old
    
    return None, None


def fix_anomalous_prices(dry_run: bool = True, delete_instead: bool = False):
    """
    Исправляет аномальные цены.
    
    Args:
        dry_run: Если True, только показывает что будет сделано, не меняет БД
        delete_instead: Если True, удаляет аномальные записи вместо попытки исправить
    """
    db = SessionLocal()
    try:
        anomalies = find_anomalous_prices(db)
        logger.info(f"Найдено аномальных записей: {len(anomalies)}")
        
        if not anomalies:
            logger.info("Аномальных цен не найдено")
            return
        
        stats = {
            "total": len(anomalies),
            "fixed": 0,
            "deleted": 0,
            "failed": 0,
        }
        
        for ph in anomalies:
            product = db.query(Product).filter_by(id=ph.product_id).first()
            product_name = product.name if product else f"ID={ph.product_id}"
            
            logger.info(f"Аномалия: Product={product_name[:60]}... Price={ph.price} Timestamp={ph.timestamp}")
            
            if delete_instead:
                if not dry_run:
                    db.delete(ph)
                    stats["deleted"] += 1
                    logger.info(f"  -> Удалено")
                else:
                    logger.info(f"  -> [DRY RUN] Будет удалено")
                continue
            
            current_price, old_price = try_split_price(ph.price)
            
            if current_price is not None:
                logger.info(f"  -> Разделено: текущая={current_price}, старая={old_price}")
                if not dry_run:
                    ph.price = current_price
                    stats["fixed"] += 1
                    logger.info(f"  -> Исправлено")
                else:
                    logger.info(f"  -> [DRY RUN] Будет исправлено на {current_price}")
            else:
                logger.warning(f"  -> Не удалось разделить цену {ph.price}")
                if not dry_run:
                    db.delete(ph)
                    stats["deleted"] += 1
                    logger.info(f"  -> Удалено (не удалось исправить)")
                else:
                    logger.info(f"  -> [DRY RUN] Будет удалено (не удалось исправить)")
                stats["failed"] += 1
        
        if not dry_run:
            db.commit()
            logger.info("Изменения сохранены в БД")
        else:
            logger.info("=== DRY RUN завершён, изменения НЕ сохранены ===")
        
        logger.info(f"Статистика: всего={stats["total"]}, исправлено={stats["fixed"]}, удалено={stats["deleted"]}, не удалось={stats["failed"]}")
        
    except Exception as e:
        logger.exception(f"Ошибка при исправлении цен: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Починка аномальных цен в PriceHistory")
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Только показать что будет сделано (по умолчанию)")
    parser.add_argument("--apply", action="store_false", dest="dry_run",
                        help="Применить изменения в БД")
    parser.add_argument("--delete", action="store_true",
                        help="Удалять аномальные записи вместо попытки исправить")
    parser.add_argument("--backup", action="store_true", default=True,
                        help="Сделать бэкап БД перед изменениями (по умолчанию)")
    parser.add_argument("--no-backup", action="store_false", dest="backup",
                        help="Не делать бэкап")
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("Запуск скрипта починки аномальных цен")
    logger.info(f"Режим: {'DRY RUN' if args.dry_run else 'APPLY'}")
    logger.info(f"Стратегия: {'удаление' if args.delete else 'попытка исправить'}")
    logger.info("=" * 60)
    
    # Бэкап перед изменениями
    if not args.dry_run and args.backup:
        logger.info("Создание бэкапа БД...")
        if not safe_create_backup():
            logger.error("Не удалось создать бэкап, прерываем")
            return 1
        logger.info("Бэкап создан успешно")
    
    fix_anomalous_prices(dry_run=args.dry_run, delete_instead=args.delete)
    
    logger.info("Готово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
