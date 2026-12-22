"""API для работы с настройками приложения."""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal, get_setting, set_setting, Setting
from dnsight.config.settings import DNS_CATEGORIES, PASSMARK_CATEGORIES
from dnsight.core.schemas import SettingUpdate

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/")
def list_settings(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Получить все настройки приложения."""
    settings = db.query(Setting).all()
    return {s.key: s.value for s in settings}


@router.get("/{key}")
def get_setting_value(key: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Получить значение настройки по ключу."""
    value = get_setting(key, db=db)
    if value is None:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found")
    return {"key": key, "value": value}


@router.put("/{key}")
def set_setting_value(
    key: str, payload: SettingUpdate, db: Session = Depends(get_db)
) -> dict[str, Any]:
    """Сохранить значение настройки по ключу."""
    set_setting(key, payload.value, db=db)
    db.commit()
    return {"key": key, "value": payload.value, "status": "saved"}


@router.get("/dns/categories")
def list_dns_categories() -> list[dict[str, str]]:
    """Получить список категорий DNS-Shop для парсинга."""
    return [
        {"key": key, "type": key, "url": url} for key, url in DNS_CATEGORIES.items()
    ]


@router.get("/passmark/categories")
def list_passmark_categories() -> list[dict[str, str]]:
    """Получить список категорий PassMark для обновления скоров."""
    return [
        {"key": key, "type": key, "url": url}
        for key, url in PASSMARK_CATEGORIES.items()
    ]
