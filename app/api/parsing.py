"""API для запуска парсинга и пересчета метрик."""

import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal
from dnsight.config.settings import CATEGORY_MAPPING as CATEGORY_TO_TYPE, DNS_CATEGORIES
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

_parsing_tasks: dict[str, dict[str, Any]] = {}


def _run_dns_parsing(task_id: str, categories: list[str]):
    """Фоновая задача парсинга DNS."""
    db = SessionLocal()
    seen_ids: set[int] = set()
    try:
        _parsing_tasks[task_id]["status"] = "running"
        _parsing_tasks[task_id]["progress"] = 0
        _parsing_tasks[task_id]["message"] = "Начинаем парсинг DNS..."

        parser = DNSParser(headless=True)
        if parser.ensure_driver() is None:
            _parsing_tasks[task_id]["status"] = "error"
            _parsing_tasks[task_id]["message"] = "Не удалось инициализировать драйвер Chrome"
            return

        total = len(categories)
        for idx, cat_key in enumerate(categories, 1):
            type_name = CATEGORY_TO_TYPE.get(cat_key)
            if not type_name:
                continue

            _parsing_tasks[task_id]["message"] = f"DNS: {cat_key} ({idx}/{total})"

            clear_seen_products(seen_ids)

            try:
                products = parser.parse_category(cat_key)
            except Exception as e:
                _parsing_tasks[task_id]["message"] = f"Ошибка парсинга {cat_key}: {e}"
                continue

            for prod in products:
                try:
                    specs = parser.parse_product_details(prod["url"])
                    save_product_and_attributes(
                        db, type_name, prod["name"], prod["url"], prod["price"], specs,
                        image_url=prod.get("image_url"), seen_ids=seen_ids,
                    )
                except Exception:
                    continue

            mark_unseen_products_inactive(db, type_name, seen_ids)
            _parsing_tasks[task_id]["progress"] = int((idx / total) * 100)

        parser.close()
        _parsing_tasks[task_id]["status"] = "completed"
        _parsing_tasks[task_id]["progress"] = 100
        _parsing_tasks[task_id]["message"] = "Парсинг DNS завершён"
    except Exception as e:
        _parsing_tasks[task_id]["status"] = "error"
        _parsing_tasks[task_id]["message"] = f"Критическая ошибка: {e}"
    finally:
        db.close()


def _run_passmark_update(task_id: str, update_cpu: bool, update_gpu: bool):
    """Фоновая задача обновления PassMark."""
    db = SessionLocal()
    try:
        _parsing_tasks[task_id]["status"] = "running"
        _parsing_tasks[task_id]["progress"] = 0
        _parsing_tasks[task_id]["message"] = "Обновление PassMark..."

        update_passmark_scores(headless=True, update_cpu=update_cpu, update_gpu=update_gpu)

        _parsing_tasks[task_id]["status"] = "completed"
        _parsing_tasks[task_id]["progress"] = 100
        _parsing_tasks[task_id]["message"] = "PassMark обновлён"
    except Exception as e:
        _parsing_tasks[task_id]["status"] = "error"
        _parsing_tasks[task_id]["message"] = f"Ошибка PassMark: {e}"
    finally:
        db.close()


def _run_recalc_scores(task_id: str):
    """Фоновая задача пересчета скоров."""
    db = SessionLocal()
    try:
        _parsing_tasks[task_id]["status"] = "running"
        _parsing_tasks[task_id]["progress"] = 0
        _parsing_tasks[task_id]["message"] = "Пересчет баллов..."

        recalculate_scores(db)

        _parsing_tasks[task_id]["status"] = "completed"
        _parsing_tasks[task_id]["progress"] = 100
        _parsing_tasks[task_id]["message"] = "Пересчет завершен"
    except Exception as e:
        _parsing_tasks[task_id]["status"] = "error"
        _parsing_tasks[task_id]["message"] = f"Ошибка пересчета: {e}"
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/dns")
def start_dns_parsing(
    background_tasks: BackgroundTasks,
    categories: list[str] | None = None,
):
    """Запуск парсинга DNS в фоновом режиме."""
    if categories is None:
        categories = [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]

    task_id = str(uuid.uuid4())
    _parsing_tasks[task_id] = {
        "status": "pending",
        "progress": 0,
        "message": "Очередь...",
        "type": "dns",
    }
    background_tasks.add_task(_run_dns_parsing, task_id, categories)
    return {"task_id": task_id, "status": "pending"}


@router.post("/passmark")
def start_passmark_update(
    background_tasks: BackgroundTasks,
    update_cpu: bool = True,
    update_gpu: bool = True,
):
    """Запуск обновления PassMark в фоновом режиме."""
    task_id = str(uuid.uuid4())
    _parsing_tasks[task_id] = {
        "status": "pending",
        "progress": 0,
        "message": "Очередь...",
        "type": "passmark",
    }
    background_tasks.add_task(_run_passmark_update, task_id, update_cpu, update_gpu)
    return {"task_id": task_id, "status": "pending"}


@router.post("/recalc")
def start_recalc_scores(
    background_tasks: BackgroundTasks,
):
    """Запуск пересчета скоров в фоновом режиме."""
    task_id = str(uuid.uuid4())
    _parsing_tasks[task_id] = {
        "status": "pending",
        "progress": 0,
        "message": "Очередь...",
        "type": "recalc",
    }
    background_tasks.add_task(_run_recalc_scores, task_id)
    return {"task_id": task_id, "status": "pending"}


@router.get("/status/{task_id}")
def get_parsing_status(task_id: str):
    """Получить статус задачи парсинга."""
    if task_id not in _parsing_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return _parsing_tasks[task_id]


@router.post("/full-cycle")
def start_full_cycle(
    background_tasks: BackgroundTasks,
    categories: list[str] | None = None,
):
    """Запуск полного цикла: DNS -> PassMark -> Пересчет."""
    if categories is None:
        categories = [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]

    task_id = str(uuid.uuid4())
    _parsing_tasks[task_id] = {
        "status": "pending",
        "progress": 0,
        "message": "Полный цикл: очередь...",
        "type": "full_cycle",
    }

    def _run_full_cycle():
        _run_dns_parsing(task_id, categories)
        if _parsing_tasks[task_id]["status"] == "completed":
            update_cpu = "CPU" in categories or any("cpu" in c.lower() for c in categories)
            update_gpu = "GPU" in categories or any("gpu" in c.lower() for c in categories)
            _run_passmark_update(task_id, update_cpu, update_gpu)
        if _parsing_tasks[task_id]["status"] == "completed":
            _run_recalc_scores(task_id)

    background_tasks.add_task(_run_full_cycle)
    return {"task_id": task_id, "status": "pending"}