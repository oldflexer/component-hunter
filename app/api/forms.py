"""API для работы с формами ввода данных."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[dict[str, Any]])
def get_forms(db: Session = Depends(get_db)):
    """Получить список доступных форм ввода."""
    return [
        {
            "id": "cpu_specs",
            "name": "Характеристики процессора",
            "fields": ["name", "socket", "tdp", "cores", "threads"],
        },
        {
            "id": "gpu_specs",
            "name": "Характеристики видеокарты",
            "fields": ["name", "chipset", "memory", "length", "power"],
        },
        {
            "id": "motherboard_specs",
            "name": "Характеристики материнской платы",
            "fields": ["name", "socket", "form_factor", "ram_slots", "pcie_slots"],
        },
    ]


@router.post("/", response_model=dict[str, Any])
def create_form_data(
    form_id: str,
    data: dict[str, Any],
    db: Session = Depends(get_db),
):
    """Сохранить данные формы."""
    return {
        "form_id": form_id,
        "data": data,
        "status": "saved",
    }
