"""API для работы с таблицами БД."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal
from dnsight.core.models import (
    Attribute,
    AttributeValue,
    BenefitHistory,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)

router = APIRouter()

MODEL_MAP = {
    "product_types": ProductType,
    "models": Model,
    "model_scores": ModelScore,
    "products": Product,
    "attributes": Attribute,
    "attribute_values": AttributeValue,
    "price_history": PriceHistory,
    "benefit_history": BenefitHistory,
}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[str])
def list_tables():
    """Получить список доступных таблиц."""
    return list(MODEL_MAP.keys())


@router.get("/{table_name}", response_model=list[dict[str, Any]])
def get_table_data(
    table_name: str,
    limit: int | None = Query(default=None, ge=0, le=1000),
    offset: int | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
):
    """Получить данные таблицы с пагинацией."""
    model = MODEL_MAP.get(table_name)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Table {table_name} not found")

    query = db.query(model)
    if offset:
        query = query.offset(offset)
    if limit:
        query = query.limit(limit)

    rows = query.all()
    return [
        {c.name: getattr(r, c.name) for c in model.__table__.columns}
        for r in rows
    ]


@router.get("/{table_name}/count", response_model=dict[str, int])
def get_table_count(table_name: str, db: Session = Depends(get_db)):
    """Получить количество строк в таблице."""
    model = MODEL_MAP.get(table_name)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Table {table_name} not found")
    return {"count": db.query(model).count()}


@router.delete("/{table_name}")
def delete_rows(
    table_name: str,
    ids: list[int],
    db: Session = Depends(get_db),
):
    """Удалить строки по ID."""
    model = MODEL_MAP.get(table_name)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Table {table_name} not found")

    db.query(model).filter(model.id.in_(ids)).delete(synchronize_session=False)
    db.commit()
    return {"deleted": len(ids)}