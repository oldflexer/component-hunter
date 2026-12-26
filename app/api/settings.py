"""API для настроек приложения."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal, get_setting, get_setting_json, set_setting, set_setting_json
from dnsight.config.settings import DNS_CATEGORIES, PASSMARK_CATEGORY_TO_TYPE, CATEGORY_MAPPING as CATEGORY_TO_TYPE

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/")
def list_settings(db: Session = Depends(get_db)):
    """Получить все настройки."""
    return {
        "dns_selected_categories": get_setting_json("dns_selected_categories", [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]),
        "passmark_selected_categories": get_setting_json("passmark_selected_categories", ["cpu", "gpu"]),
    }


@router.get("/{key}")
def get_setting_value(key: str, db: Session = Depends(get_db)):
    """Получить значение настройки по ключу."""
    value = get_setting(key)
    if value is None:
        raise HTTPException(status_code=404, detail=f"Setting {key} not found")
    return {"key": key, "value": value}


@router.put("/{key}")
def set_setting_value(key: str, value: str, db: Session = Depends(get_db)):
    """Установить значение настройки."""
    set_setting(key, value)
    return {"key": key, "value": value, "message": "Setting updated"}


@router.get("/dns/categories")
def get_dns_categories():
    """Получить доступные категории DNS."""
    return [{"key": k, "url": v, "type": CATEGORY_TO_TYPE.get(k, "")} for k, v in DNS_CATEGORIES.items()]


@router.get("/passmark/categories")
def get_passmark_categories():
    """Получить доступные категории PassMark."""
    return [{"key": k, "url": v, "type": PASSMARK_CATEGORY_TO_TYPE.get(k, "")} for k, v in PASSMARK_CATEGORY_TO_TYPE.items()]