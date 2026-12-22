"""API для аудит-лога изменений."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal
from dnsight.core.models import ChangeLog

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _safe_json_loads(val: str | None) -> dict | list | None:
    """Безопасная десериализация JSON с fallback на None при битых данных."""
    if not val:
        return None
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return None


@router.get("/", response_model=list[dict[str, Any]])
def get_change_log(
    table_name: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=100, ge=0, le=1000),
    db: Session = Depends(get_db),
):
    """Получить записи аудит-лога с фильтрами."""
    query = db.query(ChangeLog).order_by(ChangeLog.changed_at.desc())

    if table_name:
        query = query.filter_by(table_name=table_name)
    if action:
        query = query.filter_by(action=action)

    logs = query.limit(limit).all()
    return [
        {
            "id": log.id,
            "table_name": log.table_name,
            "record_id": log.record_id,
            "action": log.action,
            "old_values": _safe_json_loads(log.old_values),
            "new_values": _safe_json_loads(log.new_values),
            "changed_at": str(log.changed_at) if log.changed_at else None,
            "changed_by": log.changed_by,
        }
        for log in logs
    ]


@router.get("/{log_id}", response_model=dict[str, Any])
def get_change_log_detail(log_id: int, db: Session = Depends(get_db)):
    """Получить детали записи аудит-лога."""
    log = db.query(ChangeLog).filter_by(id=log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Log entry not found")
    return {
        "id": log.id,
        "table_name": log.table_name,
        "record_id": log.record_id,
        "action": log.action,
        "old_values": _safe_json_loads(log.old_values),
        "new_values": _safe_json_loads(log.new_values),
        "changed_at": str(log.changed_at) if log.changed_at else None,
        "changed_by": log.changed_by,
    }


@router.get("/tables", response_model=list[str])
def get_log_tables(db: Session = Depends(get_db)):
    """Получить список таблиц в аудит-логе."""
    tables = db.query(ChangeLog.table_name).distinct().all()
    return [t[0] for t in tables]


@router.get("/actions", response_model=list[str])
def get_log_actions(db: Session = Depends(get_db)):
    """Получить список действий в аудит-логе."""
    actions = db.query(ChangeLog.action).distinct().all()
    return [a[0] for a in actions]