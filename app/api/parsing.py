"""API для запуска парсинга и пересчёта метрик.

Использует Celery задачи для фонового выполнения (требует Redis сервер).
Если Celery недоступен, задачи выполняются синхронно в потоке через BackgroundTasks.
Статус задач отслеживается через Celery AsyncResult (Redis бэкенд) при наличии Celery,
и через in-memory хранилище при fallback на BackgroundTasks.
"""
import uuid
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from dnsight.config.settings import DNS_CATEGORIES, CATEGORY_MAPPING
from dnsight.core.database import SessionLocal, get_setting_json
from dnsight.core.logging import get_logger
from dnsight.parsers.dns import DNSParser
from dnsight.parsers.passmark import PassMarkParser
from dnsight.workers.saver import (
    save_product_and_attributes,
    mark_unseen_products_inactive,
    clear_seen_products,
)
from dnsight.workers.update_passmark import update_passmark_scores
from dnsight.workers.recalc import recalculate_scores

router = APIRouter()
logger = get_logger("api_parsing", "logs/api_parsing.log", mode="a")

# In-memory хранилище задач для fallback на BackgroundTasks (когда Celery недоступен)
_fallback_tasks: dict[str, dict[str, Any]] = {}


class DnsParsingRequest(BaseModel):
    categories: Optional[list[str]] = None


class PassmarkRequest(BaseModel):
    update_cpu: bool = True
    update_gpu: bool = True


class FullCycleRequest(BaseModel):
    categories: Optional[list[str]] = None


def _set_fallback_task(task_id: str, **fields):
    if task_id in _fallback_tasks:
        _fallback_tasks[task_id].update(fields)
    else:
        _fallback_tasks[task_id] = fields


def _get_fallback_task(task_id: str) -> dict[str, Any] | None:
    return _fallback_tasks.get(task_id)


def _try_celery_task(task_name: str, task_id: str, *args, **kwargs):
    """Попытка запустить задачу через Celery. Возвращает True если успешно."""
    try:
        from app.celery import celery_app
        celery_app.send_task(task_name, task_id=task_id, args=args, kwargs=kwargs)
        return True
    except (ConnectionError, OSError) as e:
        logger.warning(f"Celery недоступен ({e}), используем BackgroundTasks fallback")
        return False


# --- Фоновые задачи (используются если Celery недоступен) ---

def _run_dns_parsing(
    task_id: str,
    categories: list[str] | None,
    max_pages: int,
    max_items: int | None,
):
    """Синхронная функция запуска DNS парсинга (выполняется в потоке через BackgroundTasks)."""
    db = SessionLocal()
    seen_ids: set[int] = set()
    try:
        _set_fallback_task(task_id, status="running", progress=0, message="Инициализация парсера DNS...")

        if not categories:
            selected = get_setting_json(
                "dns_selected_categories",
                [k for k in CATEGORY_MAPPING if k in DNS_CATEGORIES],
            )
            categories = selected

        if not categories:
            _set_fallback_task(task_id, status="error", progress=100, message="Нет категорий для парсинга")
            return

        parser = DNSParser(headless=True)
        if parser.ensure_driver() is None:
            _set_fallback_task(task_id, status="error", progress=100, message="Не удалось инициализировать ChromeDriver")
            return

        total = len(categories)
        try:
            for idx, cat_key in enumerate(categories, 1):
                if cat_key not in DNS_CATEGORIES:
                    logger.warning(f"Категория {cat_key} отсутствует в конфиге, пропускаем")
                    continue

                _set_fallback_task(
                    task_id,
                    progress=int((idx - 1) / total * 100),
                    message=f"Парсинг категории {cat_key} ({idx}/{total})",
                )

                clear_seen_products(seen_ids)

                try:
                    products = parser.parse_category(cat_key, max_pages=max_pages, max_items=max_items)
                except Exception as e:
                    logger.exception(f"Ошибка парсинга {cat_key}: {e}")
                    _set_fallback_task(
                        task_id,
                        progress=int(idx / total * 100),
                        message=f"Ошибка парсинга {cat_key}: {e}",
                    )
                    continue

                logger.info(f"Категория {cat_key}: найдено {len(products)} товаров")
                type_name = CATEGORY_MAPPING.get(cat_key)
                if not type_name:
                    continue

                for prod in products:
                    try:
                        specs = parser.parse_product_details(prod["url"])
                        save_product_and_attributes(
                            db=db,
                            type_name=type_name,
                            product_name=prod["name"],
                            url=prod["url"],
                            price=prod.get("price"),
                            specs=specs,
                            image_url=prod.get("image_url"),
                            seen_ids=seen_ids,
                        )
                    except Exception as e:
                        logger.exception(f"Ошибка сохранения товара {prod.get('name')}: {e}")
                        continue

                mark_unseen_products_inactive(db, type_name=type_name, seen_ids=seen_ids)
        finally:
            parser.close()

        _set_fallback_task(
            task_id,
            status="completed",
            progress=100,
            message=f"Парсинг DNS завершён. Обработано категорий: {total}",
        )
    except Exception as e:
        logger.exception("Ошибка DNS парсинга")
        _set_fallback_task(task_id, status="error", progress=100, message=f"Ошибка: {e}")
    finally:
        db.close()


def _run_passmark(task_id: str, update_cpu: bool, update_gpu: bool):
    """Синхронная функция обновления PassMark (выполняется в потоке через BackgroundTasks)."""
    db = SessionLocal()
    try:
        _set_fallback_task(task_id, status="running", progress=0, message="Инициализация PassMark парсера...")
        update_passmark_scores(headless=True, update_cpu=update_cpu, update_gpu=update_gpu)
        _set_fallback_task(
            task_id,
            status="completed",
            progress=100,
            message="Обновление PassMark завершено",
        )
    except Exception as e:
        logger.exception("Ошибка PassMark")
        _set_fallback_task(task_id, status="error", progress=100, message=f"Ошибка: {e}")
    finally:
        db.close()


def _run_recalc(task_id: str):
    """Синхронная функция пересчёта скоров (выполняется в потоке через BackgroundTasks)."""
    db = SessionLocal()
    try:
        _set_fallback_task(task_id, status="running", progress=0, message="Пересчёт скоров и benefit...")
        recalculate_scores(db)
        _set_fallback_task(
            task_id,
            status="completed",
            progress=100,
            message="Пересчёт завершён",
        )
    except Exception as e:
        logger.exception("Ошибка пересчёта")
        _set_fallback_task(task_id, status="error", progress=100, message=f"Ошибка: {e}")
    finally:
        db.close()


def _run_full_cycle(task_id: str, categories: list[str] | None):
    """Полный цикл: DNS → PassMark → recalc (BackgroundTasks fallback)."""
    try:
        _set_fallback_task(task_id, status="running", progress=0, message="Этап 1/3: DNS парсинг...")
        _run_dns_parsing(task_id, categories, max_pages=5, max_items=10)
        task = _get_fallback_task(task_id)
        if not task:
            return

        _set_fallback_task(task_id, progress=33, message="Этап 2/3: Обновление PassMark...")
        _run_passmark(task_id, update_cpu=True, update_gpu=True)
        task = _get_fallback_task(task_id)
        if not task or task["status"] == "error":
            return

        _set_fallback_task(task_id, progress=66, message="Этап 3/3: Пересчёт скоров...")
        _run_recalc(task_id)
    except Exception as e:
        logger.exception("Ошибка полного цикла")
        _set_fallback_task(task_id, status="error", progress=100, message=f"Ошибка: {e}")


@router.post("/dns")
def start_dns_parsing(
    background_tasks: BackgroundTasks,
    req: DnsParsingRequest,
) -> dict[str, str]:
    """Запустить парсинг DNS-Shop для выбранных категорий."""
    task_id = str(uuid.uuid4())
    if not _try_celery_task("app.tasks.parsing.dns_parsing", task_id, req.categories, max_pages=5, max_items=10):
        _set_fallback_task(task_id, status="queued", progress=0, message="Задача поставлена в очередь")
        background_tasks.add_task(_run_dns_parsing, task_id, req.categories, 5, 10)
    return {"task_id": task_id, "status": "queued"}


@router.post("/passmark")
def start_passmark(
    background_tasks: BackgroundTasks,
    req: PassmarkRequest,
) -> dict[str, str]:
    """Запустить обновление скоров PassMark для CPU и GPU."""
    task_id = str(uuid.uuid4())
    if not _try_celery_task("app.tasks.parsing.passmark_update", task_id, req.update_cpu, req.update_gpu):
        _set_fallback_task(task_id, status="queued", progress=0, message="Задача поставлена в очередь")
        background_tasks.add_task(_run_passmark, task_id, req.update_cpu, req.update_gpu)
    return {"task_id": task_id, "status": "queued"}


@router.post("/recalc")
def start_recalc(
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Запустить пересчёт скоров и benefit для всех компонентов."""
    task_id = str(uuid.uuid4())
    if not _try_celery_task("app.tasks.parsing.recalc_scores", task_id):
        _set_fallback_task(task_id, status="queued", progress=0, message="Задача поставлена в очередь")
        background_tasks.add_task(_run_recalc, task_id)
    return {"task_id": task_id, "status": "queued"}


@router.post("/full-cycle")
def start_full_cycle(
    background_tasks: BackgroundTasks,
    req: FullCycleRequest,
) -> dict[str, str]:
    """Запустить полный цикл: DNS парсинг → PassMark → пересчёт benefit."""
    task_id = str(uuid.uuid4())
    if not _try_celery_task("app.tasks.parsing.full_cycle", task_id, req.categories):
        _set_fallback_task(task_id, status="queued", progress=0, message="Задача поставлена в очередь")
        background_tasks.add_task(_run_full_cycle, task_id, req.categories)
    return {"task_id": task_id, "status": "queued"}


@router.get("/status/{task_id}")
def get_parsing_status(task_id: str) -> dict[str, Any]:
    """Получить статус выполнения задачи.

    Сначала проверяет Celery AsyncResult (если Celery доступен),
    затем в-memory fallback хранилище (для BackgroundTasks).
    """
    # Пробуем получить статус через Celery
    try:
        from app.celery import celery_app
        result = celery_app.AsyncResult(task_id)
        if result.state in ("PENDING", "RECEIVED", "STARTED", "RETRY", "SUCCESS", "FAILURE", "REVOKED"):
            meta = result.info or {}
            status_map = {
                "PENDING": "queued",
                "RECEIVED": "running",
                "STARTED": "running",
                "RETRY": "running",
                "SUCCESS": "completed",
                "FAILURE": "error",
                "REVOKED": "error",
            }
            return {
                "task_id": task_id,
                "status": status_map.get(result.state, "unknown"),
                "progress": meta.get("progress", 0 if result.state == "PENDING" else 100),
                "message": meta.get("message", ""),
            }
    except Exception as e:
        logger.debug(f"Celery недоступен для проверки статуса: {e}")

    # Fallback на in-memory хранилище
    task = _get_fallback_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    return {
        "task_id": task_id,
        "status": task.get("status", "unknown"),
        "progress": task.get("progress", 0),
        "message": task.get("message", ""),
    }
