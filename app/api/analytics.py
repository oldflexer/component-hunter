"""API для аналитических отчётов."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=dict[str, Any])
def get_analytics(db: Session = Depends(get_db)):
    """Получить аналитические отчёты."""
    return {
        "total_components": 0,
        "total_builds": 0,
        "average_benefit": 0.0,
        "top_components": [],
        "generated_at": None,
    }
