"""API для диагностики состояния системы (БД, диск, парсеры)."""

import shutil
import threading
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from dnsight.core.database import SessionLocal
from dnsight.core.models import Product, ProductType, Model, ChangeLog

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Метрики API ---

class MetricsCollector:
    """Потокобезопасный сборщик метрик API."""

    def __init__(self):
        self._lock = threading.Lock()
        self.request_count: dict[str, int] = defaultdict(int)  # "METHOD:PATH:STATUS"
        self.request_duration_ms: dict[str, list[float]] = defaultdict(list)  # "METHOD:PATH"
        self.error_count: dict[str, int] = defaultdict(int)  # "METHOD:PATH"
        self.total_requests = 0
        self.total_errors = 0
        self.start_time = datetime.now(UTC)

    def record_request(
        self, method: str, path: str, status_code: int, duration_ms: float
    ) -> None:
        key = f"{method}:{path}:{status_code}"
        path_key = f"{method}:{path}"
        with self._lock:
            self.request_count[key] += 1
            self.request_duration_ms[path_key].append(duration_ms)
            self.total_requests += 1
            if status_code >= 400:
                self.error_count[path_key] += 1
                self.total_errors += 1

    def get_metrics(self) -> dict[str, Any]:
        with self._lock:
            return {
                "total_requests": self.total_requests,
                "total_errors": self.total_errors,
                "uptime_seconds": (datetime.now(UTC) - self.start_time).total_seconds(),
                "by_endpoint": {
                    key: {
                        "count": count,
                        "errors": self.error_count.get(key.rsplit(":", 1)[0], 0),
                    }
                    for key, count in sorted(self.request_count.items())
                },
                "response_times_ms": {
                    path_key: {
                        "count": len(times),
                        "avg_ms": round(sum(times) / len(times), 2),
                        "max_ms": round(max(times), 2),
                        "min_ms": round(min(times), 2),
                    }
                    for path_key, times in sorted(self.request_duration_ms.items())
                },
            }


metrics_collector = MetricsCollector()


def _check_database(db: Session) -> dict[str, Any]:
    """Проверить состояние базы данных."""
    try:
        product_count = db.query(Product).count()
        model_count = db.query(Model).count()
        type_count = db.query(ProductType).count()
        changelog_count = db.query(ChangeLog).count()
        return {
            "status": "ok",
            "tables": {
                "products": product_count,
                "models": model_count,
                "product_types": type_count,
                "changelog": changelog_count,
            },
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def _check_disk() -> dict[str, Any]:
    """Проверить свободное место на диске."""
    try:
        total, used, free = shutil.disk_usage(".")
        return {
            "status": "ok",
            "total_bytes": total,
            "used_bytes": used,
            "free_bytes": free,
            "free_percent": round(free / total * 100, 2) if total > 0 else 0,
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def _check_sqlite_integrity(db: Session) -> dict[str, Any]:
    """Проверить целостность SQLite."""
    try:
        result = db.execute(text("PRAGMA integrity_check")).fetchall()
        integrity_ok = all(row[0] == "ok" for row in result)
        return {
            "status": "ok" if integrity_ok else "error",
            "integrity_check": [row[0] for row in result],
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


@router.get("/", response_model=dict[str, Any])
def get_system_diagnostics(db: Session = Depends(get_db)):
    """Получить общую диагностику системы: БД, диск, общее состояние."""
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "database": _check_database(db),
        "disk": _check_disk(),
        "sqlite_integrity": _check_sqlite_integrity(db),
    }


@router.get("/database", response_model=dict[str, Any])
def get_database_diagnostics(db: Session = Depends(get_db)):
    """Получить диагностику только базы данных."""
    return _check_database(db)


@router.get("/health/db", response_model=dict[str, Any])
def get_db_health(db: Session = Depends(get_db)):
    """Проверка подключения к БД ( lightweight health check)."""
    try:
        db.execute(text("SELECT 1")).fetchone()
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "database": "disconnected", "error": str(e)}


@router.get("/metrics", response_model=dict[str, Any])
def get_api_metrics():
    """Получить метрики API: количество запросов, время ответа, ошибки."""
    return metrics_collector.get_metrics()


@router.get("/disk", response_model=dict[str, Any])
def get_disk_diagnostics():
    """Получить диагностику диска."""
    return _check_disk()
