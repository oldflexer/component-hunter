"""Celery конфигурация для фоновых задач DNSight.

Требует Redis сервер для брокера и результатов.
Запуск воркера: celery -A app.celery worker --loglevel=info
"""

import os
from celery import Celery

# Redis URL из переменной окружения или значение по умолчанию
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "dnsight",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks.parsing"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 час на задачу
    task_soft_time_limit=3300,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)
