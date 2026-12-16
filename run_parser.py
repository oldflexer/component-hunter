import time
import logging
import asyncio
import os
from dnsight.core.database import init_db, get_db, get_setting_json
from dnsight.parsers.dns import DNSParser
from dnsight.workers.saver import save_product_and_attributes
from dnsight.config.settings import DNS_CATEGORIES, CATEGORY_MAPPING as CATEGORY_TO_TYPE, ITEM_SLEEP_DELAY
from dnsight.core.logging import setup_logging

# Импорт функций бэкапа
from dnsight.core.backup import create_backup, safe_create_backup

os.makedirs("logs", exist_ok=True)
setup_logging(level=logging.INFO, log_file="logs/parser.log", mode='a')

logger = logging.getLogger(__name__)

def parse_and_save_category(parser, db, category_key: str, max_pages: int = 1, max_items: int = 3):
    type_name = CATEGORY_TO_TYPE[category_key]
    logger.info(f"Парсинг категории {category_key} -> {type_name}")
    products = parser.parse_category(category_key, max_pages=max_pages, max_items=max_items)
    logger.info(f"Найдено товаров: {len(products)}")
    
    for idx, prod in enumerate(products, 1):
        logger.info(f"[{idx}/{len(products)}] Обработка: {prod['name']}")
        specs = parser.parse_product_details(prod['url'])
        save_product_and_attributes(
            db=db,
            type_name=type_name,
            product_name=prod['name'],
            url=prod['url'],
            price=prod['price'],
            specs=specs,
            image_url=prod.get('image_url'),
        )
        time.sleep(ITEM_SLEEP_DELAY)
    logger.info(f"Категория {category_key} завершена.\n")

def main():
    logger.info("Запуск парсера DNSight")
    init_db()
    db = get_db()

    # Бэкап перед парсингом
    def log_callback(msg):
        logger.info(msg)
    
    safe_create_backup(text_callback=log_callback)

    parser = DNSParser(headless=False)
    if parser.ensure_driver() is None:
        logger.error("Не удалось инициализировать драйвер Chrome. Парсинг DNS невозможен.")
        logger.info("Установите Google Chrome и попробуйте снова.")
        return
    try:
        # Загружаем выбранные категории из БД
        selected_categories = get_setting_json("dns_selected_categories", 
                                               [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES])
        logger.info(f"Выбрано категорий для парсинга: {len(selected_categories)}")
        
        for cat_key in selected_categories:
            if cat_key not in DNS_CATEGORIES:
                logger.warning(f"Категория {cat_key} отсутствует в конфиге, пропускаем")
                continue
            parse_and_save_category(parser, db, cat_key, max_pages=10, max_items=None)  # все товары
    except Exception as e:
        logger.exception("Критическая ошибка в основном цикле")
    finally:
        parser.close()
        db.close()
    logger.info("Парсинг завершён")

if __name__ == "__main__":
    main()