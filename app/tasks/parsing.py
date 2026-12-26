"""Celery задачи для фонового парсинга и пересчёта метрик.

Запуск воркера: celery -A app.celery worker --loglevel=info
Требует Redis сервер (см. REDIS_URL в app/celery.py).

Статус задач отслеживается через Celery result backend (Redis).
Прогресс задач обновляется через self.update_state().
"""
import uuid
from typing import Any, Optional

from dnsight.config.settings import DNS_CATEGORIES, CATEGORY_MAPPING
from dnsight.core.database import SessionLocal, get_setting_json
from dnsight.core.logging import get_logger
from dnsight.parsers.dns import DNSParser
from dnsight.parsers.passmark import PassMarkParser
from dnsight.workers.recalc import recalculate_scores
from dnsight.workers.update_passmark import update_passmark_scores
from dnsight.workers.saver import (
    save_product_and_attributes,
    mark_unseen_products_inactive,
    clear_seen_products,
)

from app.celery import celery_app

logger = get_logger("celery_parsing", "logs/celery_parsing.log", mode="a")


def _update_task_state(self, task_id: str, status: str, progress: int, message: str):
    """Обновить состояние задачи через Celery update_state."""
    self.update_state(
        state=status,
        meta={
            "task_id": task_id,
            "progress": progress,
            "message": message,
        },
    )


@celery_app.task(bind=True, name="app.tasks.parsing.dns_parsing")
def dns_parsing_task(
    self, task_id: str, categories: Optional[list[str]] = None,
    max_pages: int = 5, max_items: Optional[int] = 10,
) -> dict[str, Any]:
    """Запуск DNS парсинга в фоне через Celery."""
    db = SessionLocal()
    try:
        _update_task_state(self, task_id, "RUNNING", 0, "Инициализация парсера DNS...")

        if not categories:
            selected = get_setting_json(
                "dns_selected_categories",
                [k for k in CATEGORY_MAPPING if k in DNS_CATEGORIES],
            )
            categories = selected

        if not categories:
            _update_task_state(self, task_id, "FAILURE", 100, "Нет категорий для парсинга")
            return {"status": "error", "message": "Нет категорий для парсинга"}

        parser = DNSParser(headless=True)
        if parser.ensure_driver() is None:
            _update_task_state(self, task_id, "FAILURE", 100, "Не удалось инициализировать ChromeDriver")
            return {"status": "error", "message": "Не удалось инициализировать ChromeDriver"}

        total = len(categories)
        seen_ids = set()
        try:
            for idx, cat_key in enumerate(categories, 1):
                if cat_key not in DNS_CATEGORIES:
                    logger.warning(f"Категория {cat_key} отсутствует в конфиге, пропускаем")
                    continue
                progress = int((idx - 1) / total * 100)
                _update_task_state(
                    self, task_id, "RUNNING", progress,
                    f"Парсинг категории {cat_key} ({idx}/{total})",
                )
                clear_seen_products(seen_ids)
                products = parser.parse_category(cat_key, max_pages=max_pages, max_items=max_items)
                logger.info(f"Категория {cat_key}: найдено {len(products)} товаров")
                for prod in products:
                    try:
                        type_name = CATEGORY_MAPPING[cat_key]
                        specs = parser.parse_product_details(prod["url"])
                        save_product_and_attributes(
                            db=db,
                            type_name=type_name,
                            product_name=prod["name"],
                            url=prod["url"],
                            price=prod.get("price"),
                            specs=specs,
                            image_url=prod.get("image_url"),
                        )
                    except Exception as e:
                        logger.exception(f"Ошибка сохранения товара {prod.get('name')}: {e}")
                mark_unseen_products_inactive(db, type_name=CATEGORY_MAPPING.get(cat_key), seen_ids=seen_ids)
        finally:
            parser.close()

        _update_task_state(
            self, task_id, "SUCCESS", 100,
            f"Парсинг DNS завершён. Обработано категорий: {total}",
        )
        return {"status": "completed", "message": f"Обработано категорий: {total}"}
    except Exception as e:
        logger.exception("Ошибка DNS парсинга")
        _update_task_state(self, task_id, "FAILURE", 100, f"Ошибка: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, name="app.tasks.parsing.passmark_update")
def passmark_task(
    self, task_id: str, update_cpu: bool = True, update_gpu: bool = True,
) -> dict[str, Any]:
    """Обновление скоров PassMark в фоне через Celery."""
    db = SessionLocal()
    try:
        _update_task_state(self, task_id, "RUNNING", 0, "Инициализация PassMark парсера...")
        update_passmark_scores(headless=True, update_cpu=update_cpu, update_gpu=update_gpu)
        _update_task_state(
            self, task_id, "SUCCESS", 100, "Обновление PassMark завершено",
        )
        return {"status": "completed", "message": "Обновление PassMark завершено"}
    except Exception as e:
        logger.exception("Ошибка PassMark")
        _update_task_state(self, task_id, "FAILURE", 100, f"Ошибка: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, name="app.tasks.parsing.recalc_scores")
def recalc_task(self, task_id: str) -> dict[str, Any]:
    """Пересчёт скоров и benefit в фоне через Celery."""
    db = SessionLocal()
    try:
        _update_task_state(self, task_id, "RUNNING", 0, "Пересчёт скоров и benefit...")
        recalculate_scores(db)
        _update_task_state(
            self, task_id, "SUCCESS", 100, "Пересчёт завершён",
        )
        return {"status": "completed", "message": "Пересчёт завершён"}
    except Exception as e:
        logger.exception("Ошибка пересчёта")
        _update_task_state(self, task_id, "FAILURE", 100, f"Ошибка: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, name="app.tasks.parsing.full_cycle")
def full_cycle_task(
    self, task_id: str, categories: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Полный цикл: DNS → PassMark → recalc через Celery chain.

    Использует Celery chain для последовательного выполнения этапов без блокировки воркера.
    """
    try:
        _update_task_state(self, task_id, "RUNNING", 0, "Этап 1/3: DNS парсинг...")

        # Создаём chain: dns_parsing → passmark_update → recalc_scores
        # Каждая задача получает task_id для отслеживания прогресса через общий result backend
        from celery import chain

        chain(
            dns_parsing_task.s(task_id, categories, 5, 10)
            | passmark_task.s(task_id, True, True)
            | recalc_task.s(task_id)
        ).apply_async()

        return {"status": "completed", "message": "Полный цикл запущен через Celery chain"}
    except Exception as e:
        logger.exception("Ошибка полного цикла")
        _update_task_state(self, task_id, "FAILURE", 100, f"Ошибка: {e}")
        return {"status": "error", "message": str(e)}
