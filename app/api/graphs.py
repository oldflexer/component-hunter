"""API для работы с графиками и визуализацией."""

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


@router.get("/{chart_type}", response_model=dict[str, Any])
def get_chart_data(
    chart_type: str,
    db: Session = Depends(get_db),
):
    """Получить данные для графика указанного типа."""
    supported = ["price_distribution", "benefit_distribution", "score_distribution", "component_count"]
    if chart_type not in supported:
        return {"chart_type": chart_type, "data": [], "error": "unsupported chart type"}
    return {
        "chart_type": chart_type,
        "data": [],
        "generated_at": None,
    }
